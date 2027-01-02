"""Speaks Hebrew, on this computer, sentence by sentence while the answer is still being written."""

import hashlib
import logging
import os
import queue
import re
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

log = logging.getLogger("mouth")
RATE = 48_000
TICK = RATE // 100

# Two voices mixed, how deep, how much metal, and how much room around it.
VOICES = {
    "deus": {"mix": {"david": 0.55, "michael": 0.45}, "deep": 0.93, "metal": 0.16, "room": 0.10, "pace": 1.05},
    "deep": {"mix": {"michael": 0.7, "jonathan": 0.3}, "deep": 0.87, "metal": 0.22, "room": 0.13, "pace": 1.08},
    "clean": {"mix": {"david": 1.0}, "deep": 0.98, "metal": 0.0, "room": 0.03, "pace": 1.0},
}
_NAME = re.compile("dˈaʔus")


def speakable(text: str) -> str:
    """Only what a person would say: no links, marks or pictures."""
    text = re.sub(r"```.*?(```|$)", " ", text, flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[*_`#>|~^<{}\\\[\]]+", " ", text)
    text = re.sub("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D]", "", text)
    text = re.sub(r"\s+[-–—]\s+", ", ", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str, whole: bool, eager: bool = False) -> tuple[list[str], str]:
    """What can be said already, and what has to wait for more words. eager: the first words, which somebody waits for."""
    found, rest = [], text
    while True:
        match = re.search(r"[.!?…]+[\"'”)]*(?=\s)|\n+", rest)
        if not match:
            break
        ready, rest = rest[:match.end()].strip(), rest[match.end():]
        if ready:
            found.append(ready)
    if not whole and len(rest) > (34 if eager and not found else 90):  # A long sentence starts at its comma.
        at = rest.rfind(", ", 12 if eager and not found else 30, 120)
        if at > 0:
            found.append(rest[:at + 1])
            rest = rest[at + 1:]
    if whole and rest.strip():
        found.append(rest.strip())
        rest = ""
    return found, rest


def _shape(sound: np.ndarray, rate: int, recipe: dict) -> np.ndarray:
    """The character of the voice: deeper, with a thin metal echo, in a small room."""
    from scipy.signal import butter, resample_poly, sosfilt

    sound = resample_poly(sound, RATE // 100, int(rate * recipe["deep"]) // 100)
    low = sosfilt(butter(2, 190, "low", fs=RATE, output="sos"), sound)
    high = sosfilt(butter(2, 3200, "high", fs=RATE, output="sos"), sound)
    sound = sosfilt(butter(2, 65, "high", fs=RATE, output="sos"), sound + 0.35 * low + 0.22 * high)
    if recipe["metal"]:
        shine, at = np.zeros(len(sound) + RATE // 10), np.arange(len(sound))
        for delay, sway, sign in ((0.0067, 0.00035, 1), (0.0113, 0.00050, -1), (0.0179, 0.00042, 1)):
            moved = at - (delay + sway * np.sin(2 * np.pi * 0.7 * at / RATE + delay * 900)) * RATE
            shine[:len(sound)] += sign * np.interp(moved, at, sound, left=0.0)
        sound = np.pad(sound, (0, RATE // 10)) + recipe["metal"] * 1.6 * shine
    if recipe["room"]:
        tail = np.zeros(len(sound) + RATE // 4)
        tail[:len(sound)] = sound
        for delay, strength in ((0.031, 0.8), (0.047, 0.6), (0.071, 0.45), (0.109, 0.3), (0.149, 0.2)):
            start = int(delay * RATE)
            tail[start:start + len(sound)] += recipe["room"] * strength * sound[:len(tail) - start]
        sound = tail
    loud = np.sqrt(np.mean(sound[np.abs(sound) > 0.01] ** 2)) if np.any(np.abs(sound) > 0.01) else 1.0
    return np.tanh(sound * (0.16 / loud) * 1.2) / 1.2


class Voice:
    def __init__(self, models: Path, cache: Path, name: str = "deus", threads: int = 0):
        os.environ["POLYG2P_DATA"] = str(models / "voice/frontend/polyg2p_data")
        from blue_onnx import BlueTTS, load_voice_style

        self._folder, self._load, self.cache = models / "voice/voices", load_voice_style, cache
        cache.mkdir(parents=True, exist_ok=True)
        self._engine = BlueTTS(onnx_dir=str(models / "voice/onnx"), style_json=str(self._folder / "david.json"))
        self._g2p, self._lock = self._engine.tts.g2p, threading.Lock()
        self._words = self._g2p.phonemize
        self._g2p.phonemize = lambda *a, **k: _NAME.sub("dˈeʔus", self._words(*a, **k))  # It reads his name as "Da'us".
        self.choose(name)

    def choose(self, name: str) -> None:
        recipe = VOICES.get(name, VOICES["deus"])
        styles = {n: self._load([str(self._folder / f"{n}.json")]) for n in recipe["mix"]}
        mixed = next(iter(styles.values()))
        for part in ("ttl", "dp"):
            setattr(mixed, part, sum(w * np.asarray(getattr(styles[n], part)) for n, w in recipe["mix"].items()).astype(np.float32))
        self._style, self._recipe, self.name = mixed, recipe, name

    def speak(self, text: str, pace: float = 1.0, keep: bool = False) -> np.ndarray:
        """48 kHz, between -1 and 1. Short lines that come again are kept on the disk."""
        place = self.cache / (hashlib.sha256(f"3{self.name}{self._recipe}{pace:.2f}{text}".encode()).hexdigest()[:24] + ".npy")
        if keep and place.exists():
            try:
                return np.load(place).astype(np.float32) / 32767
            except (OSError, ValueError):
                place.unlink(missing_ok=True)
        with self._lock:
            sound, rate = self._engine.synthesize(text, lang="he", style=self._style, speed=self._recipe["pace"] * pace)
        loud = np.flatnonzero(np.abs(sound) > 0.012)
        sound = sound[max(0, loud[0] - 900):loud[-1] + 2600] if len(loud) else sound
        sound = _shape(sound, rate, self._recipe).astype(np.float32)
        if keep:
            np.save(place, (sound * 32767).astype(np.int16))
        return sound


def tone(*notes: tuple[float, float], loud: float = 0.10) -> np.ndarray:
    """A short soft sound, from pairs of hertz and seconds."""
    parts = []
    for hertz, seconds in notes:
        at = np.arange(int(RATE * seconds)) / RATE
        parts.append(np.sin(2 * np.pi * hertz * at) * np.minimum(1, at / 0.008) * np.exp(-at * 5 / seconds) * loud)
    return np.concatenate(parts).astype(np.float32)


SOUNDS = {"wake": ((392, 0.07), (587, 0.16)), "sleep": ((587, 0.07), (392, 0.18)), "mute": ((294, 0.09), (220, 0.16)),
          "open": ((440, 0.07), (660, 0.14)), "alarm": ((660, 0.18), (880, 0.18), (660, 0.18), (880, 0.34))}


class Speaker:
    """The loudspeakers. Pulls 10 ms at a time, and tells the ears exactly what is being played."""

    def __init__(self, played, device: bool = True):
        self._played, self._wait, self._lock = played, deque(), threading.Lock()
        self.volume, self.duck, self._last = 1.0, 1.0, 0.0
        self.playing_since = 0.0
        self.level = 0.0
        self.problem = ""
        self._stream, self.closed = None, False
        if device:
            threading.Thread(target=self._keep_open, daemon=True, name="speaker").start()

    @property
    def busy(self) -> bool:
        return bool(self._wait) or time.monotonic() - self._last < 0.12

    def add(self, sound: np.ndarray, mark=None) -> None:
        """mark() is called when this sound begins."""
        with self._lock:
            self._wait.append([sound, 0, mark])

    def clear(self) -> None:
        with self._lock:
            if self._wait:  # A very short fade instead of a click.
                sound, at, _ = self._wait[0]
                tail = sound[at:at + TICK * 2]
                self._wait.clear()
                self._wait.append([tail * np.linspace(1, 0, len(tail), dtype=np.float32), 0, None])

    def pull(self) -> np.ndarray:
        out, filled, marks = np.zeros(TICK, np.float32), 0, []
        with self._lock:
            while filled < TICK and self._wait:
                sound, at, mark = item = self._wait[0]
                if mark:
                    marks.append(mark)
                    item[2] = None
                part = sound[at:at + TICK - filled]
                out[filled:filled + len(part)] = part
                filled += len(part)
                item[1] += len(part)
                if item[1] >= len(sound):
                    self._wait.popleft()
        if filled:
            self._last = time.monotonic()
        for mark in marks:
            mark()
        out *= self.volume * self.duck
        self.level = float(np.sqrt(np.mean(out ** 2)))
        samples = (np.clip(out, -1, 1) * 32767).astype(np.int16)
        self._played(samples, RATE)
        return samples

    def _keep_open(self) -> None:
        import sounddevice

        def fill(out, _frames, _time, _status):
            out[:] = self.pull().tobytes()

        beat = [time.monotonic()]

        def steady(out, frames, when, status):
            beat[0] = time.monotonic()
            fill(out, frames, when, status)

        while not self.closed:
            try:
                self._stream = sounddevice.RawOutputStream(samplerate=RATE, blocksize=TICK, channels=1, dtype="int16", callback=steady)
                self._stream.start()
                beat[0], self.problem = time.monotonic(), ""
                while not self.closed and self._stream.active and time.monotonic() - beat[0] < 3:
                    time.sleep(0.5)
                self._stream.abort()
                self._stream.close()
            except Exception as exc:
                if str(exc) != self.problem:
                    log.warning("No loudspeaker: %s", exc)
                self.problem = str(exc)
                time.sleep(3)


class Mouth:
    """Takes words as they come. on_line(text) is called when a sentence begins to sound."""

    def __init__(self, voice: Voice, speaker: Speaker, on_line=lambda text: None):
        self.voice, self.speaker, self.on_line = voice, speaker, on_line
        self.pace = 1.0
        self._work: queue.Queue = queue.Queue()
        self._rest, self._number, self._making = "", 0, 0
        self._lock = threading.Lock()
        self.first_sound = self.last_sound = 0.0  # When this answer began to sound, and when its last sentence did.
        threading.Thread(target=self._run, daemon=True, name="mouth").start()

    @property
    def busy(self) -> bool:
        return self._making > 0 or self.speaker.busy

    def words(self, piece: str) -> None:
        """A piece of an answer that is still being written."""
        with self._lock:
            ready, self._rest = sentences(self._rest + piece, False, not self.first_sound and not self._making)
            for line in ready:
                self._put(line)

    def end(self) -> None:
        with self._lock:
            ready, self._rest = sentences(self._rest, True)
            for line in ready:
                self._put(line)

    def say(self, text: str, keep: bool = False) -> None:
        with self._lock:
            for line in sentences(text, True)[0]:
                self._put(line, keep)

    def sound(self, name: str) -> None:
        self.speaker.add(tone(*SOUNDS[name]))

    def _put(self, line: str, keep: bool = False) -> None:
        line = speakable(line)
        if re.search(r"\w", line):
            self._making += 1
            self._work.put((self._number, line, keep))

    def stop(self) -> None:
        with self._lock:
            self.first_sound = 0.0
            self._number += 1
            self._rest = ""
            self.speaker.clear()

    def wait(self, seconds: float = 60) -> None:
        until = time.monotonic() + seconds
        while self.busy and time.monotonic() < until:
            time.sleep(0.03)

    def _run(self) -> None:
        while True:
            number, line, keep = self._work.get()
            try:
                if number == self._number:
                    sound = self.voice.speak(line, self.pace, keep)
                    with self._lock:
                        if number == self._number:
                            self.speaker.add(sound, lambda line=line: self._begin(line))
            except Exception:
                log.exception("A sentence could not be said")
            finally:
                self._making -= 1

    def _begin(self, line: str) -> None:
        self.last_sound = time.monotonic()
        self.first_sound = self.first_sound or self.last_sound
        try:
            self.on_line(line)
        except Exception:
            log.exception("The caption failed")
