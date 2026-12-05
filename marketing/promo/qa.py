"""Frame and sound check of a rendered promo. Claude does not watch video, so every check is on frames.

usage: python3 qa.py <workdir> [video]     (video defaults to <workdir>/prime-promo.mp4)
writes <workdir>/qa/:
  moments.jpg      one frame at every caption change and every scene start (labelled with its time)
  strip-XX.jpg     a frame every 0.1 s from 0.3 s before to 0.4 s after each scene change (jumps, freezes, holes)
  report.json      black frames, frozen stretches, loudness and true peak of the delivered file
Look at the sheets themselves: an automated check that passed does not prove something is on screen.
"""
import json, os, re, subprocess, sys

W = sys.argv[1]
V = sys.argv[2] if len(sys.argv) > 2 else os.path.join(W, 'prime-promo.mp4')
Q = os.path.join(W, 'qa'); os.makedirs(Q, exist_ok=True)
tl = json.load(open(os.path.join(W, 'timeline.json'), encoding='utf8'))
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', V]))
w_out = int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0', V]))
TW = 270 if w_out >= 1080 else 270  # thumbnails 270 px wide, 9:16


def sheet(times, out, cols):
    """Grab one frame per time, label it, tile into one image."""
    tmp = os.path.join(Q, 'tmp'); os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    for i, t in enumerate(times):
        t = min(max(t, 0), dur - 0.04)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', V, '-frames:v', '1', '-vf',
                        f"scale={TW}:-2,drawtext=text='{t:.2f}s':x=8:y=8:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6",
                        os.path.join(tmp, f'{i:04d}.png')], check=True)
    rows = (len(times) + cols - 1) // cols
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '1', '-i', os.path.join(tmp, '%04d.png'), '-vf',
                    f'tile={cols}x{rows}:padding=4:color=0x333333', '-frames:v', '1', out], check=True)


# 1. key moments: every caption chunk start (from the subtitle file if present) and every scene start
moments = set(round(l['start'] + 0.15, 2) for l in tl['lines'])
srt = os.path.join(W, 'prime-promo.he.srt')
if os.path.exists(srt):
    for m in re.finditer(r'(\d\d):(\d\d):(\d\d),(\d\d\d) -->', open(srt, encoding='utf8').read()):
        h, mi, s, ms = map(int, m.groups()); moments.add(round(h * 3600 + mi * 60 + s + ms / 1000 + 0.12, 2))
moments = sorted(moments)
sheet(moments, os.path.join(Q, 'moments.jpg'), cols=8)

# 2. strips around every scene change, a frame per 0.1 s
for i, l in enumerate(tl['lines']):
    a = l['start']
    sheet([a - 0.3 + k * 0.1 for k in range(8)], os.path.join(Q, f'strip-{i:02d}-{l["id"]}.jpg'), cols=8)

# 3. automated checks: black frames, freezes, loudness
err = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', V, '-vf', 'blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.002:d=0.7',
                      '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
black = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', err)
freeze = re.findall(r'freeze_start: ([\d.]+)', err)
ln = json.loads(re.findall(r'\{[^{}]*\}', err)[-1])
report = {'duration': round(dur, 2), 'frames_checked': len(moments) + 8 * len(tl['lines']),
          'black': black, 'frozen_from': freeze, 'loudness_I': ln['input_i'], 'true_peak': ln['input_tp'],
          'loudness_ok': abs(float(ln['input_i']) + 14) <= 0.5 and float(ln['input_tp']) <= -1.0}
json.dump(report, open(os.path.join(Q, 'report.json'), 'w'), indent=1)
print(json.dumps(report, indent=1))
