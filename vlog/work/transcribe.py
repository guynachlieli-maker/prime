import json,glob,os,soundfile as sf
from faster_whisper import WhisperModel
m=WhisperModel("/workspace/prime/vlog/work/models/whisper-large-v3-turbo-ct2",device="cpu",compute_type="int8",cpu_threads=4)
out=json.load(open('/workspace/prime/vlog/work/transcript.json')) if os.path.exists('/workspace/prime/vlog/work/transcript.json') else {}
for f in sorted(glob.glob("/workspace/prime/vlog/work/audio/*.wav")):
    b=os.path.basename(f)[:-4]
    if b in out: continue
    segs,_=m.transcribe(sf.read(f,dtype='float32')[0],language="he",word_timestamps=True,vad_filter=False,beam_size=5,condition_on_previous_text=False)
    out[b]=[{"s":s.start,"e":s.end,"t":s.text,"w":[{"w":w.word,"s":w.start,"e":w.end} for w in s.words]} for s in segs]
    print(b,[ (round(s['s'],1),s['t']) for s in out[b]],flush=True)
json.dump(out,open("/workspace/prime/vlog/work/transcript.json","w"),ensure_ascii=False,indent=1)
