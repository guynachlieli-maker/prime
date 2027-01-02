"""How fast sentences are understood on this computer, in several ways. Usage: speed.py MODELS"""
import os, subprocess, sys, time
from pathlib import Path
models = Path(sys.argv[1]).resolve(); body = Path(__file__).resolve().parents[1] / "body"; sys.path.insert(0, str(body))
if len(sys.argv) > 2:
    import numpy as np, sense, windows
    from faster_whisper import WhisperModel
    kind, threads = sys.argv[2], int(sys.argv[3])
    if "fast" in sys.argv: windows.full_speed()
    listen = sense.Listener.__new__(sense.Listener); import threading
    listen._model, listen._lock, listen.hint, listen._words = WhisperModel(str(models / "whisper-he"), device="cpu", compute_type=kind, cpu_threads=threads), threading.Lock(), "דאוס", None
    sound = np.load("speech.npy"); took = []
    for _ in range(4): text = listen(sound); took.append(round(listen.took, 2))
    print(kind, threads, sys.argv[4:], {k: v for k, v in os.environ.items() if k.startswith(("CT2", "MKL", "OMP", "KMP"))}, took, text, flush=True)
else:
    import numpy as np, mouth
    from scipy.signal import resample_poly
    voice = mouth.Voice(models, Path("lines")); style = voice._load([str(models / "voice/voices/david.json")])
    sound, rate = voice._engine.synthesize("תזכיר לי מחר בבוקר לקחת את התיק.", lang="he", style=style)
    np.save("speech.npy", (resample_poly(sound, 160, rate // 100) * 15000).astype(np.int16)); del voice
    print(os.cpu_count(), os.environ.get("PROCESSOR_IDENTIFIER"), flush=True)
    for env, *args in (({"CT2_VERBOSE": "1"}, "int8", "4"), ({}, "int8", "2"), ({}, "int8", "3"), ({}, "int8", "4", "fast"), ({}, "int8_float32", "4"), ({}, "float32", "4"),
                       ({"CT2_USE_MKL": "1"}, "int8", "4"), ({"CT2_USE_MKL": "0"}, "int8", "4"), ({"CT2_USE_EXPERIMENTAL_PACKED_GEMM": "1"}, "int8", "4"), ({"KMP_BLOCKTIME": "0"}, "int8", "4")):
        done = subprocess.run([sys.executable, "-X", "utf8", __file__, str(models), *args], env=os.environ | env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(done.stdout, *(l for l in done.stderr.splitlines() if "ISA" in l or "backend" in l.lower() or "Error" in l or " - " in l), sep="\n", flush=True)
