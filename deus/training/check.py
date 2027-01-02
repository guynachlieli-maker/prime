"""Step 4. How often real speech by other people, never used in training, wakes him."""
import os,sys,glob,numpy as np,soundfile as sf; B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../body'); sys.path.insert(0,B)
import ears; from pathlib import Path; from multiprocessing import Pool
F=sorted(glob.glob('fleurs/test/*.wav'))[460:]
def go(fs):
    C=ears.CallDetector(Path('models/wake'),B+'/call.npz'); R=[]
    for f in fs:
        x=np.r_[np.zeros(20000),sf.read(f)[0]*32767]; C.reset(); R.append((max(C.feed(x[i:i+1280]) for i in range(0,len(x)-1280,1280)),len(x)/16000))
    return R
R=sum(Pool(4).map(go,[F[i::4] for i in range(4)]),[]); s=np.array([r[0] for r in R]); h=sum(r[1] for r in R)/3600
print(round(h,2),'hours of real speech by other people;', {t:int((s>t).sum()) for t in (.12,.3,.5,.9,.93,.97)},'of',len(s))
