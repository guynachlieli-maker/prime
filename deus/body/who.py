"""Knows one voice from another, on this computer only.

A network (WeSpeaker ResNet34, CC BY 4.0) turns speech into 256 numbers that depend on the speaker. The average over a few
sentences is the voiceprint. It prevents mistakes. It is not a lock: a recording can pass.
"""

import base64
import json
import os
from pathlib import Path

import numpy as np

from ears import RATE, session

_FRAME, _STEP, _SIZE, _BANDS = 400, 160, 512, 80


def _mel_bank() -> np.ndarray:
    def mel(hertz):
        return 1127 * np.log(1 + np.asarray(hertz, float) / 700)

    points = np.linspace(mel(20), mel(RATE / 2), _BANDS + 2)
    bins = mel(np.arange(_SIZE // 2) * RATE / _SIZE)
    rising = (bins[None] - points[:-2, None]) / (points[1] - points[0])
    falling = (points[2:, None] - bins[None]) / (points[1] - points[0])
    return np.clip(np.minimum(rising, falling), 0, None)


_BANK, _WINDOW = _mel_bank(), 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(_FRAME) / (_FRAME - 1))


def spectrum(samples: np.ndarray) -> np.ndarray:
    """Log mel energies as Kaldi computes them, which is what the network learned from."""
    count = 1 + (len(samples) - _FRAME) // _STEP
    frames = samples.astype(np.float64)[np.arange(_FRAME)[None] + _STEP * np.arange(count)[:, None]]
    frames -= frames.mean(1, keepdims=True)
    frames[:, 1:] -= 0.97 * frames[:, :-1].copy()
    frames[:, 0] *= 0.03
    power = np.abs(np.fft.rfft(frames * _WINDOW, _SIZE)[:, :-1]) ** 2
    return np.log(np.maximum(power @ _BANK.T, 1.2e-7))


class Voices:
    """likeness() is about 1 for the same voice and about 0 for a stranger. None when there is too little speech."""

    def __init__(self, model: Path, saved: Path):
        self._model, self._saved, self.print = session(model, 2), saved, None
        self.voiced = 0.0  # Seconds of speech in what was compared last.
        self.name = None   # How this person says his name. One word is too short for the other.
        self.usual = 0.55  # How alike this person's own sentences are to the voiceprint.
        try:
            kept = json.loads(unlock(saved.read_bytes()))
            self.print = np.frombuffer(base64.b64decode(kept["print"]), "<f4")
            self.usual = kept["usual"]
            self.name = np.frombuffer(base64.b64decode(kept["name"]), "<f4") if kept.get("name") else None
        except (OSError, ValueError, KeyError):
            pass

    def embed(self, samples: np.ndarray) -> np.ndarray | None:
        if len(samples) < RATE * 0.4:
            return None
        found = spectrum(samples)
        loud = found.mean(1)
        found = found[loud > np.percentile(loud, 95) - 5.5]  # Without the silence around the words.
        if len(found) < 25:
            return None
        self.voiced = len(found) / 100
        found = (found - found.mean(0))[:800].astype(np.float32)
        vector = self._model.run(None, {"feats": found[None]})[0][0]
        return vector / np.linalg.norm(vector)

    def likeness(self, samples: np.ndarray) -> float | None:
        vector = self.embed(samples)
        if vector is None or self.print is None:
            return None
        alike = float(vector @ self.print)
        # The same word is alike in any mouth, so how he says the name counts only together with the voice itself.
        return max(alike, (alike + float(vector @ self.name)) / 2) if self.name is not None and self.voiced < 1.8 else alike

    def mine(self, samples: np.ndarray, sure: bool = False) -> bool:
        """Short words say little about who speaks, so they need less. An approval needs more, and never a doubt."""
        if self.print is None:
            return not sure
        alike = self.likeness(samples)
        if alike is None:
            return not sure
        long = min(1.0, max(0.0, (self.voiced - 0.5) / 1.5))
        need = self.usual * (0.42 + 0.23 * long) + (0.07 if sure else 0)
        return alike >= need

    def learn(self, takes: list[np.ndarray], names: list[np.ndarray] = ()) -> bool:
        """False when the sentences do not sound like one person."""
        vectors = [v for v in map(self.embed, takes) if v is not None]
        if len(vectors) < 3:
            return False
        middle = np.mean(vectors, 0)
        middle /= np.linalg.norm(middle)
        # Each against the others, so that none is compared with itself.
        alone = []
        for i, vector in enumerate(vectors):
            rest = np.mean([v for j, v in enumerate(vectors) if j != i], 0)
            alone.append(float(vector @ rest / np.linalg.norm(rest)))
        if min(alone) < 0.3:
            return False
        self.print, self.usual = middle.astype("<f4"), float(np.clip(np.mean(alone), 0.45, 0.85))
        short = [v for v in map(self.embed, names) if v is not None]
        if short:
            name = np.mean(short, 0)
            self.name = (name / np.linalg.norm(name)).astype("<f4")
        kept = {"print": self.print, "name": self.name}
        self._saved.write_bytes(lock(json.dumps({k: base64.b64encode(v.tobytes()).decode() for k, v in kept.items() if v is not None}
                                                | {"usual": self.usual}).encode()))
        return True

    def forget(self) -> None:
        self.print = self.name = None
        self._saved.unlink(missing_ok=True)


# -- Windows keeps it readable only for this user ------------------------------

def _protect(data: bytes, forward: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    given = Blob(len(data), ctypes.cast(ctypes.create_string_buffer(data, len(data)), ctypes.POINTER(ctypes.c_char)))
    result = Blob()
    call = ctypes.windll.crypt32.CryptProtectData if forward else ctypes.windll.crypt32.CryptUnprotectData
    if not call(ctypes.byref(given), None, None, None, None, 1, ctypes.byref(result)):
        raise ValueError("Windows could not open the voiceprint")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.windll.kernel32.LocalFree(result.data)


def lock(data: bytes) -> bytes:
    return _protect(data, True) if os.name == "nt" else data


def unlock(data: bytes) -> bytes:
    return _protect(data, False) if os.name == "nt" else data
