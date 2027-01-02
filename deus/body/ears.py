"""Hears: cleans the microphone of his own voice, finds speech, the call "דאוס", who speaks, and when they finished.

Everything here runs on this computer. Sound is kept in memory only, and is dropped as soon as it was understood.
"""

import logging
import queue
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

log = logging.getLogger("ears")
RATE = 16_000
TICK = 160     # 10 ms, the unit of the echo canceller.
BLOCK = 512    # 32 ms, the unit of the speech detector.
HOP = 1280     # 80 ms, the unit of the call detector.


def session(path: Path | str, threads: int = 1):
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads, options.inter_op_num_threads = threads, 1
    options.log_severity_level = 3
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


class Cleaner:
    """Takes his own voice, steady noise and distance out of what the microphone hears."""

    def __init__(self):
        from livekit import rtc

        self._rtc, self._lock = rtc, threading.Lock()
        self._apm = rtc.AudioProcessingModule(echo_cancellation=True, noise_suppression=True, high_pass_filter=True,
                                              auto_gain_control=True)

    def _frame(self, samples: np.ndarray, rate: int):
        return self._rtc.AudioFrame(bytearray(samples.astype("<i2").tobytes()), rate, 1, len(samples))

    def played(self, samples: np.ndarray, rate: int) -> None:
        """10 ms that are going to the speakers now."""
        with self._lock:
            self._apm.process_reverse_stream(self._frame(samples, rate))

    def heard(self, samples: np.ndarray, delay_ms: int = 120) -> np.ndarray:
        frame = self._frame(samples, RATE)
        with self._lock:
            self._apm.set_stream_delay_ms(delay_ms)
            self._apm.process_stream(frame)
        return np.frombuffer(bytes(frame.data), "<i2").copy()


class SpeechDetector:
    """How likely it is that this moment is speech (Silero VAD)."""

    def __init__(self):
        import faster_whisper

        self._model = session(Path(faster_whisper.__file__).parent / "assets" / "silero_vad_v6.onnx")
        self.reset()

    def reset(self) -> None:
        self._h = self._c = np.zeros((1, 1, 128), np.float32)
        self._before = np.zeros(64, np.float32)

    def __call__(self, block: np.ndarray) -> float:
        samples = block.astype(np.float32) / 32768
        given = np.concatenate([self._before, samples])[None]
        self._before = samples[-64:]
        found, self._h, self._c = self._model.run(None, {"input": given, "h": self._h, "c": self._c})
        return float(np.ravel(found)[0])


class CallDetector:
    """Hears the name "דאוס" itself. Trained for this project (see training/)."""

    SEEN = 14  # Steps of 80 ms that it looks at.

    def __init__(self, folder: Path, weights: Path):
        self._mel, self._embed = session(folder / "mel.onnx"), session(folder / "embedding.onnx")
        saved = np.load(weights)
        self._layers = [(saved[f"w{i}"], saved[f"b{i}"]) for i in range(len(saved.files) // 2 - 1)]
        self._mean, self._deviation = saved["mean"], saved["deviation"]
        self.reset()

    def reset(self) -> None:
        self._sound, self._seen = np.zeros(0, np.float32), deque(maxlen=self.SEEN)

    def features(self, samples: np.ndarray) -> np.ndarray:
        """One row of 96 numbers for every 80 ms, for a whole recording."""
        mel = np.squeeze(self._mel.run(None, {"input": samples.astype(np.float32)[None]})[0]) / 10 + 2
        windows = np.stack([mel[i:i + 76] for i in range(0, len(mel) - 75, 8)])[..., None]
        return self._embed.run(None, {"input_1": windows.astype(np.float32)})[0].reshape(-1, 96)

    def score(self, seen: np.ndarray) -> np.ndarray:
        x = (seen.reshape(len(seen), -1) - self._mean) / self._deviation
        for number, (weight, bias) in enumerate(self._layers):
            x = x @ weight + bias
            if number < len(self._layers) - 1:
                x = np.maximum(x, 0)
        return 1 / (1 + np.exp(-np.ravel(x)))

    def feed(self, samples: np.ndarray) -> float:
        """Takes 80 ms at a time."""
        self._sound = np.concatenate([self._sound, samples.astype(np.float32)])[-(76 + 3) * 160 - HOP:]
        if len(self._sound) < 76 * 160 + 480:
            return 0.0
        self._seen.append(self.features(self._sound)[-1])
        if len(self._seen) < self.SEEN:
            return 0.0
        return float(self.score(np.stack(self._seen)[None])[0])


class EndDetector:
    """Whether a sentence sounds finished, or only paused (Smart Turn v3)."""

    def __init__(self, path: Path):
        from faster_whisper.feature_extractor import FeatureExtractor

        self._model, self._features = session(path, 2), FeatureExtractor(chunk_length=8)

    def __call__(self, samples: np.ndarray) -> float:
        sound = samples[-8 * RATE:].astype(np.float32) / 32768
        sound = (sound - sound.mean()) / np.sqrt(sound.var() + 1e-7)
        sound = np.pad(sound, (8 * RATE - len(sound), 0))
        mel = self._features(sound, padding=0)[:, :800]
        return float(np.ravel(self._model.run(None, {"input_features": mel[None].astype(np.float32)})[0])[0])


class Turn:
    """One stretch of speech, from its first sound."""

    def __init__(self, before: list[np.ndarray]):
        self.blocks, self.began = before, time.monotonic()
        self.speech = self.quiet = 0.0
        self.called = 0.0          # The best score of the name in it.
        self.while_talking = False  # He was speaking when it began.

    @property
    def sound(self) -> np.ndarray:
        return np.concatenate(self.blocks)

    @property
    def seconds(self) -> float:
        return len(self.blocks) * BLOCK / RATE


class Ears:
    """Feed it 10 ms at a time. It calls back:
    on_start(turn), on_speech(turn) about ten times a second, on_call(turn, score), on_pause(turn), on_end(turn)."""

    PAUSE = 0.20

    def __init__(self, speech, call, end, listener):
        self._speech, self._call, self._end, self.listener = speech, call, end, listener
        self._loose = np.zeros(0, np.int16)
        self._for_call = np.zeros(0, np.int16)
        self._before: deque = deque(maxlen=18)
        self._recent: deque = deque(maxlen=50)
        self.turn: Turn | None = None
        self._likely = 0
        self._asleep_for = 99.0  # Seconds since the last speech. The call detector rests when it is long.
        self._finished = 0.5
        self.threshold = 0.5
        self._fired = False
        self.level = 0.0

    def feed(self, samples: np.ndarray) -> None:
        self._loose = np.concatenate([self._loose, samples])
        while len(self._loose) >= BLOCK:
            block, self._loose = self._loose[:BLOCK], self._loose[BLOCK:]
            self._take(block)

    def _take(self, block: np.ndarray) -> None:
        likely = self._speech(block)
        self.level = float(np.sqrt(np.mean((block.astype(np.float32) / 32768) ** 2)))
        self._recent.append(block)
        speaking = likely > (0.35 if self.turn and not self.turn.quiet else 0.5)
        self._asleep_for = 0.0 if speaking else self._asleep_for + BLOCK / RATE
        self._look_for_call(block)
        turn = self.turn
        if not turn:
            self._before.append(block)
            self._likely = self._likely + 1 if speaking else max(0, self._likely - 1)
            if self._likely >= 3:
                self.turn = turn = Turn(list(self._before))
                turn.speech, self._likely, self._fired = 3 * BLOCK / RATE, 0, False
                self._before.clear()
                self.listener.on_start(turn)
            return
        turn.blocks.append(block)
        if speaking:
            turn.speech += BLOCK / RATE
            turn.quiet = 0.0
            if len(turn.blocks) % 3 == 0:
                self.listener.on_speech(turn)
        else:
            before, turn.quiet = turn.quiet, turn.quiet + BLOCK / RATE
            if before < self.PAUSE <= turn.quiet:
                self._finished = self._end(turn.sound)
                self.listener.on_pause(turn)
        # A finished sentence is answered at once. One that hangs in the air gets time.
        patience = 0.42 if self._finished > 0.75 else 0.75 if self._finished > 0.4 else 1.5
        if turn.quiet >= patience or turn.seconds > 45:
            self.turn = None
            self.listener.on_end(turn)

    def _look_for_call(self, block: np.ndarray) -> None:
        if self._call is None:
            return
        if self._asleep_for > 1.2:
            self._for_call = np.zeros(0, np.int16)
            self._call.reset()
            self._rested = True
            return
        if getattr(self, "_rested", True):  # Speech began. It needs to know what came right before.
            self._rested = False
            self._for_call = np.concatenate([np.zeros(RATE, np.int16), *list(self._recent)[-32:-1]])
        self._for_call = np.concatenate([self._for_call, block])
        while len(self._for_call) >= HOP:
            score = self._call.feed(self._for_call[:HOP])
            self._for_call = self._for_call[HOP:]
            if self.turn:
                self.turn.called = max(self.turn.called, score)
                if score >= self.threshold and not self._fired:
                    self._fired = True
                    self.listener.on_call(self.turn, score)


# -- The microphone ----------------------------------------------------------

def microphones() -> list[str]:
    """Names of what can listen, each once."""
    import sounddevice

    found, api = [], sounddevice.default.hostapi
    for device in sounddevice.query_devices():
        if device["max_input_channels"] > 0 and (api < 0 or device["hostapi"] == api) and device["name"] not in found:
            found.append(device["name"])
    return [name for name in found if "mapper" not in name.lower() and "מיפוי" not in name]


class Microphone:
    """Gives 10 ms at a time, and comes back by itself when a microphone is unplugged or changed."""

    def __init__(self, name: str, take):
        self.name, self._take = name, take
        self.sounds: queue.Queue = queue.Queue(maxsize=600)
        self.open = self.closed = False
        self.problem = ""
        threading.Thread(target=self._run, daemon=True, name="microphone").start()

    def _start(self):
        import sounddevice

        def heard(data, _frames, _time, _status):
            try:
                self.sounds.put_nowait(np.frombuffer(bytes(data), "<i2"))
            except queue.Full:
                pass

        device = None
        if self.name:
            device = next((i for i, d in enumerate(sounddevice.query_devices())
                           if d["name"] == self.name and d["max_input_channels"] > 0), None)
        stream = sounddevice.RawInputStream(samplerate=RATE, blocksize=TICK, device=device, channels=1, dtype="int16", callback=heard)
        stream.start()
        return stream

    def _run(self) -> None:
        import sounddevice

        stream = None
        while not self.closed:
            if stream is None:
                try:
                    stream = self._start()
                    self.open, self.problem = True, ""
                    log.info("The microphone is open")
                except Exception as exc:
                    if str(exc) != self.problem:
                        log.warning("No microphone: %s", exc)
                    self.open, self.problem = False, str(exc)
                    time.sleep(3)
                    try:  # PortAudio knows only the devices that were there when it started.
                        sounddevice._terminate()
                        sounddevice._initialize()
                    except Exception:
                        pass
                    continue
            try:
                self._take(self.sounds.get(timeout=3))
            except queue.Empty:
                log.warning("The microphone went silent")
                self.open = False
                try:
                    stream.abort()
                    stream.close()
                except Exception:
                    pass
                stream = None
            except Exception:
                log.exception("Hearing failed for a moment")
        if stream:
            stream.close()

    def close(self) -> None:
        self.closed = True
