#!/usr/bin/env python3
"""Track the speaker's face through a video, and optionally reframe it to vertical.

Uses MediaPipe's face detector (model fetched once into ~/.cache/prime-video).
Writes a smoothed face track as JSON, for placing text away from the face,
punch-in zooms centred on it, or a vertical crop that follows it.

Usage:
    python3 marketing/tools/face_track.py talk.mp4                 # -> talk.face.json
    python3 marketing/tools/face_track.py talk.mp4 --reframe out.mp4 [--aspect 9:16]

Track JSON: {"width", "height", "fps", "samples": [{"t", "cx", "cy", "size", "found"}]}
with cx, cy and size as fractions of the frame (size = face box height).
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_detector/"
             "blaze_face_short_range/float16/latest/blaze_face_short_range.tflite")
CACHE = Path.home() / ".cache" / "prime-video" / "models"


def model_path() -> Path:
    p = CACHE / "blaze_face_short_range.tflite"
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, p)
    return p


def probe(video: str):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:format=duration", "-of", "json", video],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return d["streams"][0]["width"], d["streams"][0]["height"], float(d["format"]["duration"])


def detect(det, frame):
    """Face boxes (x, y, w, h) in frame pixels. The detector is a short-range
    (selfie) model, so when the whole frame finds nothing, scan overlapping
    square tiles: a face that is small in a wide shot is big enough in a tile."""
    import mediapipe as mp
    import numpy as np

    def run(img, ox=0, oy=0):
        im = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img))
        return [(d.bounding_box.origin_x + ox, d.bounding_box.origin_y + oy,
                 d.bounding_box.width, d.bounding_box.height, d.categories[0].score)
                for d in det.detect(im).detections]

    found = run(frame)
    if found:
        return found
    h, w = frame.shape[:2]
    side = min(h, w) // 2
    step = side // 2
    for y in range(0, max(1, h - side + 1), step):
        for x in range(0, max(1, w - side + 1), step):
            found += run(frame[y:y + side, x:x + side], x, y)
    # one box per face: keep the best-scoring box among overlapping ones
    found.sort(key=lambda b: -b[4])
    keep = []
    for b in found:
        if all(abs((b[0] + b[2] / 2) - (k[0] + k[2] / 2)) > k[2] / 2
               or abs((b[1] + b[3] / 2) - (k[1] + k[3] / 2)) > k[3] / 2 for k in keep):
            keep.append(b)
    return keep


def track(video: str, rate: float, smooth: float):
    import mediapipe as mp
    import numpy as np
    from mediapipe.tasks.python import BaseOptions, vision

    W, H, dur = probe(video)
    sw = 960
    sh = int(round(H * sw / W / 2) * 2)
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=str(model_path())),
        min_detection_confidence=0.5))
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={rate},scale={sw}:{sh}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frame_bytes = sw * sh * 3
    raw, prev = [], None
    i = 0
    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        boxes = detect(det, np.frombuffer(buf, np.uint8).reshape(sh, sw, 3))
        pick = None
        if boxes:
            if prev is None:   # biggest face first
                b = max(boxes, key=lambda b: b[2] * b[3])
            else:              # then the one nearest the last position
                b = min(boxes, key=lambda b: ((b[0] + b[2] / 2) / sw - prev[0]) ** 2
                        + ((b[1] + b[3] / 2) / sh - prev[1]) ** 2)
            pick = ((b[0] + b[2] / 2) / sw, (b[1] + b[3] / 2) / sh, b[3] / sh)
            prev = pick
        raw.append((i / rate, pick))
        i += 1
    proc.wait()
    det.close()
    if not raw:
        sys.exit("no frames decoded")

    # Fill gaps (no face found) by holding the nearest found value, then smooth
    # forwards and backwards so the virtual camera glides without lag.
    found = [p for _, p in raw if p]
    if not found:
        sys.exit("no face found in the video")
    vals, last = [], found[0]
    for _, p in raw:
        last = p or last
        vals.append(list(last))
    a = 1.0 / max(1.0, smooth * rate)
    for rng in (range(1, len(vals)), range(len(vals) - 2, -1, -1)):
        for k in rng:
            j = k - 1 if rng.step == 1 else k + 1
            vals[k] = [vals[j][c] + a * (vals[k][c] - vals[j][c]) for c in range(3)]
    samples = [{"t": round(t, 3), "cx": round(v[0], 4), "cy": round(v[1], 4),
                "size": round(v[2], 4), "found": p is not None}
               for (t, p), v in zip(raw, vals)]
    return {"width": W, "height": H, "duration": dur, "fps": rate, "samples": samples}


def reframe(video: str, tr: dict, out: str, aspect: str):
    aw, ah = (float(x) for x in aspect.split(":"))
    W, H = tr["width"], tr["height"]
    cw = int(H * aw / ah) // 2 * 2
    if cw >= W:
        sys.exit(f"the video is already narrower than {aspect}")
    xs = [min(max(s["cx"] * W - cw / 2, 0), W - cw) for s in tr["samples"]]
    cmd_file = Path(out).with_suffix(".crop-cmds.txt")
    cmd_file.write_text("".join(f"{s['t']:.3f} crop x {x:.1f};\n" for s, x in zip(tr["samples"], xs)))
    ow, oh = (1080, 1920) if aspect == "9:16" else (cw, H)
    vf = (f"sendcmd=f='{cmd_file}',crop=w={cw}:h={H}:x={xs[0]:.1f}:y=0,"
          f"scale={ow}:{oh}:flags=lanczos,setsar=1")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", vf, "-c:v", "libx264",
                    "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", out],
                   check=True)
    cmd_file.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("-o", "--output", help="track JSON (default: <video>.face.json)")
    ap.add_argument("--rate", type=float, default=10, help="samples per second, default 10")
    ap.add_argument("--smooth", type=float, default=0.5,
                    help="seconds of camera smoothing, default 0.5 (bigger = calmer)")
    ap.add_argument("--reframe", metavar="OUT.mp4", help="also render a crop that follows the face")
    ap.add_argument("--aspect", default="9:16", help="crop aspect for --reframe, default 9:16")
    args = ap.parse_args()

    tr = track(args.video, args.rate, args.smooth)
    out = Path(args.output) if args.output else Path(args.video).with_suffix(".face.json")
    out.write_text(json.dumps(tr, indent=1))
    hit = sum(s["found"] for s in tr["samples"])
    print(f"face found in {hit}/{len(tr['samples'])} samples -> {out}")
    if args.reframe:
        reframe(args.video, tr, args.reframe, args.aspect)
        print(f"reframed {args.aspect} -> {args.reframe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
