import json, subprocess, os, sys, concurrent.futures as cf
W = "/workspace/prime/vlog/work/"
tl = json.load(open(W + "timeline2.json"))
S = "/workspace/prime/vlog/source/"
SEGD = W + "seg2/"; os.makedirs(SEGD, exist_ok=True)
VOICE = "highpass=f=90,afftdn=nr=14:nf=-40,equalizer=f=320:t=q:w=1.2:g=-3,equalizer=f=3200:t=q:w=1.0:g=3.5,equalizer=f=7500:t=q:w=1:g=-2,acompressor=threshold=-22dB:ratio=3:attack=5:release=90:makeup=3"
CC = "eq=contrast=1.05:saturation=1.1:brightness=0.006,colorbalance=rs=0.02:bs=-0.03"


def run(c, quiet=False):
    r = subprocess.run(c, capture_output=True, text=True)
    if r.returncode:
        print("FAIL", " ".join(c)[:400]); print(r.stderr[-1500:]); sys.exit(1)


def zexpr(s):
    z = s.get("zoom", 1.0); c = s.get("crash")
    if not c: return None if z == 1 else f"{z}"
    t0, d = c[0], c[1]; amt = c[2] if len(c) > 2 else 0.3; snap = c[3] if len(c) > 3 else None
    ramp = f"{z}*(1+{amt}*min(1,max(0,(n/30-{t0})/{d})))"
    return f"if(lt(n/30,{snap}),{ramp},{z})" if snap else ramp


def do_seg(s):
    out = SEGD + s["id"] + ".mkv"; d = s["dur"]
    if os.path.exists(out) and not os.environ.get("REDO"): return
    if s["kind"] == "card":
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x0B1B2B:s=1920x1080:r=30:d={d}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out]); return
    if s["kind"] == "photo":
        n = round(d * 30)
        run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", W + f"scenes/{s['id']}/%05d.png", "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out]); return
    sp = s["speed"]; src = S + s["src"] + ".mp4"
    pre = ["-noautorotate"] if s["noauto"] else []
    setp = f"setpts=PTS/{sp}," if sp != 1 else ""
    if s["vertical"]:
        vf = f"[0:v]{setp}fps=30,split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=40:6,eq=brightness=-0.12[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,{CC},format=yuv420p[v]"
    else:
        ze = zexpr(s)
        zf = f",scale=w='1920*({ze})':h='1080*({ze})':eval=frame,crop=1920:1080" if ze else ""
        vf = f"[0:v]{setp}fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080{zf},{CC},format=yuv420p[v]"
    run(["ffmpeg", "-v", "error", "-y", *pre, "-ss", str(s["i"]), "-t", str(round((s["o"] - s["i"]), 4)), "-i", src, "-filter_complex", vf, "-map", "[v]", "-an", "-frames:v", str(round(d * 30)), "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", out])


def do_audio(s):
    if s["kind"] != "clip" or not s["voice"]: return
    out = SEGD + s["id"] + ".wav"; d = s["dur"]; sp = s["speed"]
    if os.path.exists(out) and not os.environ.get("REDO"): return
    tail = "loudnorm=I=-17:TP=-2:LRA=9" if d >= 3 else "volume=3dB"
    tempo = f",atempo={sp}" if sp != 1 else ""
    af = f"aresample=48000,aformat=channel_layouts=stereo,{VOICE}{tempo},{tail},atrim=0:{d},apad=whole_dur={d},afade=t=in:d=0.015,afade=t=out:st={max(0, d-0.03)}:d=0.03"
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["i"]), "-t", str(round(s["o"] - s["i"], 4)), "-i", S + s["src"] + ".mp4", "-vn", "-af", af, "-t", str(d), "-c:a", "pcm_s16le", "-ar", "48000", out])


segs = tl["segs"]
with cf.ThreadPoolExecutor(3) as ex:
    list(ex.map(do_seg, segs)); list(ex.map(do_audio, segs))
print("segments done", flush=True)

# ---- blocks (split at transitions)
blocks = []
for s in segs:
    if s.get("tr") and blocks: blocks.append([s])
    else:
        if not blocks: blocks.append([])
        blocks[-1].append(s)
bf = []
for k, b in enumerate(blocks):
    lst = SEGD + f"blk{k}.txt"; open(lst, "w").write("".join(f"file '{SEGD}{s['id']}.mkv'\n" for s in b))
    out = SEGD + f"blk{k}.mkv"; bf.append(out)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
print("blocks", len(blocks), flush=True)

inp = []
for f in bf: inp += ["-i", f]
fc = []; prev = "[0:v]"
for k in range(1, len(blocks)):
    s = blocks[k][0]; ttype, tdur = s["tr"]
    lab = f"[x{k}]"
    fc.append(f"{prev}[{k}:v]xfade=transition={ttype}:duration={s['ov']}:offset={s['t0']}{lab}")
    prev = lab
GRADE = "eq=contrast=1.04:saturation=1.08,curves=all='0/0 0.22/0.19 0.78/0.82 1/1',vignette=PI/5.5,noise=alls=7:allf=t+u,format=yuv420p"
fc.append(f"{prev}{GRADE}[v]")
run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[v]", "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30", W + "base2.mkv"])
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", W + "base2.mkv"], capture_output=True, text=True).stdout)
