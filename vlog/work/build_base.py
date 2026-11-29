import json,subprocess,os,sys
tl=json.load(open("/workspace/prime/vlog/work/timeline.json"))
S="/workspace/prime/vlog/source/"; W="/workspace/prime/vlog/work/seg/"; os.makedirs(W,exist_ok=True)
VOICE="highpass=f=90,afftdn=nr=14:nf=-40,equalizer=f=320:t=q:w=1.2:g=-3,equalizer=f=3200:t=q:w=1.0:g=3.5,equalizer=f=7500:t=q:w=1:g=-2,acompressor=threshold=-22dB:ratio=3:attack=5:release=90:makeup=3,loudnorm=I=-16:TP=-2:LRA=9"
CC="eq=contrast=1.06:saturation=1.12:brightness=0.008:gamma=1.02,colorbalance=rs=0.02:bs=-0.03"
def run(c): 
    r=subprocess.run(c,capture_output=True,text=True)
    if r.returncode: print(" ".join(c)[:300]); print(r.stderr[-1500:]); sys.exit(1)
files=[]
for s in tl["segs"]:
    out=W+s["id"]+".mkv"; d=s["dur"]; files.append(out)
    if s["kind"]!="clip":
        run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"color=c=0x0B1B2B:s=1920x1080:r=30:d={d}","-f","lavfi","-i",f"anullsrc=r=48000:cl=stereo","-t",str(d),"-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-c:a","pcm_s16le",out]); continue
    z=s.get("zoom",1.0); sp=s["speed"]
    base="scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"
    zoom=f",scale=iw*{z}:-2,crop=1920:1080" if z>1 else ""
    setp=f",setpts=PTS/{sp}" if sp!=1 else ""
    if s.get("vertical"):
        vf=f"[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=40:6,eq=brightness=-0.12[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30{setp},{CC},format=yuv420p[v]"
    else:
        vf=f"[0:v]fps=30,{base}{zoom}{setp},{CC},format=yuv420p[v]"
    if s["voice"]:
        af=f"[0:a]aresample=48000,aformat=channel_layouts=stereo,{VOICE},atrim=0:{d},apad=whole_dur={d}[a]"
    else:
        af=f"anullsrc=r=48000:cl=stereo,atrim=0:{d}[a]"
    run(["ffmpeg","-v","error","-y","-ss",str(s["i"]),"-t",str(d*sp),"-i",S+s["src"]+".mp4","-filter_complex",vf+";"+af,"-map","[v]","-map","[a]","-t",str(d),"-c:v","libx264","-crf","16","-preset","fast","-pix_fmt","yuv420p","-c:a","pcm_s16le","-ar","48000",out])
    print("ok",s["id"],flush=True)
open(W+"list.txt","w").write("".join(f"file '{f}'\n" for f in files))
run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",W+"list.txt","-c","copy","/workspace/prime/vlog/work/base.mkv"])
run(["ffmpeg","-v","error","-y","-i","/workspace/prime/vlog/work/base.mkv","-vn","-c:a","pcm_s16le","/workspace/prime/vlog/work/voice.wav"])
print(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0","/workspace/prime/vlog/work/base.mkv"],capture_output=True,text=True).stdout)
