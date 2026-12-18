#!/usr/bin/env python3
"""Word-level transcript of a video or audio file, Hebrew by default.

Runs locally with faster-whisper and ivrit-ai's Whisper model (set up by
marketing/setup-hebrew-asr.sh). Writes the JSON shape that the cut-silences,
cut-mistakes and short-form-edit skills read:

    {"language": "he", "audio_duration_secs": 12.3,
     "words": [{"text": "שלום", "start": 0.42, "end": 0.81, "type": "word"}, ...]}

Usage:
    python3 marketing/tools/transcribe_words.py raw.mp4            # -> raw.json
    python3 marketing/tools/transcribe_words.py raw.mp4 -o t.json --language en
"""
import argparse
import json
import os
import sys
from pathlib import Path

DEFAULT_MODEL = os.environ.get("FFMPEG_SKILL_ASR_MODEL", "ivrit-ai/whisper-large-v3-turbo-ct2")


SR = 16000


def speech_chunks(audio, min_gap=0.45, pad=0.15, max_len=28.0):
    """Sample ranges of speech, split at pauses of at least min_gap seconds."""
    import numpy as np

    hop = int(0.02 * SR)
    n = len(audio) // hop
    if n == 0:
        return [(0, len(audio))]
    rms = np.sqrt(np.mean(audio[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    thresh = max(np.percentile(db, 95) - 30, -55)
    voiced = db > thresh
    chunks, start, last_voiced = [], None, None
    gap_frames = int(min_gap / 0.02)
    for i, v in enumerate(voiced):
        if v:
            if start is None:
                start = i
            elif (i - start) * 0.02 > max_len and i - last_voiced > 2:
                chunks.append((start, last_voiced + 1)); start = i
            last_voiced = i
        elif start is not None and i - last_voiced >= gap_frames:
            chunks.append((start, last_voiced + 1)); start = None
    if start is not None:
        chunks.append((start, last_voiced + 1))
    chunks = [(a, b) for a, b in chunks if (b - a) * 0.02 >= 0.12]  # clicks and breaths
    p = int(pad / 0.02)
    out = [(max(0, a - p) * hop, min(n, b + p) * hop) for a, b in chunks]
    return out or [(0, len(audio))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("media", help="video or audio file")
    ap.add_argument("-o", "--output", help="output JSON (default: next to the input, .json)")
    ap.add_argument("--language", default="he", help="language code, default he")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"default {DEFAULT_MODEL}")
    ap.add_argument("--no-split", dest="split", action="store_false",
                    help="one pass over the whole file instead of one pass per stretch of speech")
    args = ap.parse_args()

    media = Path(args.media)
    if not media.is_file():
        print(f"not found: {media}", file=sys.stderr)
        return 1
    out = Path(args.output) if args.output else media.with_suffix(".json")

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    try:
        from faster_whisper import WhisperModel, decode_audio
    except ImportError:
        print("faster-whisper is missing: run marketing/setup-hebrew-asr.sh", file=sys.stderr)
        return 1

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    audio = decode_audio(str(media), sampling_rate=SR)
    duration = len(audio) / SR
    # Whisper tends to write a repeated take only once, which hides retakes from
    # cut-mistakes. Transcribing each stretch of speech between pauses on its own
    # keeps the transcript verbatim.
    chunks = speech_chunks(audio) if args.split else [(0, len(audio))]
    words = []
    for a, b in chunks:
        segments, _ = model.transcribe(
            audio[a:b], language=args.language, word_timestamps=True,
            condition_on_previous_text=False, vad_filter=False,
        )
        off = a / SR
        for seg in segments:
            # Whisper invents short stock phrases ("תודה רבה") in near-silence:
            # a short, low-confidence segment is dropped.
            if seg.end - seg.start < 1.0 and seg.avg_logprob < -0.6:
                continue
            for w in seg.words or []:
                text = w.word.strip()
                if text:
                    words.append({"text": text, "start": round(off + w.start, 3),
                                  "end": round(off + w.end, 3), "type": "word"})

    out.write_text(
        json.dumps(
            {"language": args.language, "audio_duration_secs": round(duration, 3), "words": words},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"{len(words)} words, {duration:.1f}s -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
