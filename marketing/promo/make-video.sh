#!/usr/bin/env bash
# usage: marketing/promo/make-video.sh <workdir> [draft]   (expects screens/, vo/ etc. in <workdir>)
#   draft: 15 s of the busiest stretch at 540x960 with sound -> <workdir>/draft.mp4. Approve the look on it first;
#          every round of fixes stays at draft size. Render the full video only when nothing is left to fix.
#   (no flag): full render, mix at -14 LUFS (two-pass, linear), encode, then frame/sound QA into <workdir>/qa/.
set -euo pipefail
W="$1"; MODE="${2:-full}"; D="$(cd "$(dirname "$0")" && pwd)"
cp "$D"/{comp.html,render.cjs,score.py,layout.py,tts.py,script.json,mix.py,qa.py,srt.py,overlap.cjs} "$W"/
python3 "$W/layout.py" "$W"
python3 "$W/score.py" "$W"
python3 "$W/mix.py" "$W"
python3 "$W/srt.py" "$W"
node "$W/overlap.cjs" "$W"   # fails if the caption covers a chip or seal
FPS=30
if [ "$MODE" = draft ]; then
  # busiest 15 s = the window with the most spoken words
  read -r A B < <(python3 -c "
import json; tl = json.load(open('$W/timeline.json')); ws = [w['t'] for l in tl['lines'] for w in l['words']]
best = max((sum(a <= t < a + 15 for t in ws), a) for a in [x / 2 for x in range(0, int(max(0, tl['total'] - 15) * 2) + 1)])[1]
print(int(best * $FPS), int((best + 15) * $FPS))")
  rm -rf "$W/frames-draft"
  DRAFT=1 node "$W/render.cjs" "$W" $FPS "$A" "$B"
  ffmpeg -y -v error -framerate $FPS -start_number "$A" -i "$W/frames-draft/f%05d.jpg" -ss "$(python3 -c "print($A/$FPS)")" -t 15 -i "$W/mix.wav" \
    -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest "$W/draft.mp4"
  echo "draft: $W/draft.mp4 (from $(python3 -c "print($A/$FPS)") s)"
  exit 0
fi
node "$W/render.cjs" "$W" $FPS
ffmpeg -y -v error -framerate $FPS -i "$W/frames/f%05d.jpg" -i "$W/mix.wav" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -movflags +faststart -c:a aac -b:a 256k -shortest "$W/prime-promo.mp4"
python3 "$W/qa.py" "$W"
