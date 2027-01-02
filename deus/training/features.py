"""Step 2. Turns the sounds into what the detector sees: in rooms, with noise, and with every moment of real speech by others.

python features.py 4
"""
import sys,glob,random,numpy as np,soundfile as sf,os,time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../body'))
from pathlib import Path
import ears
M=Path('models/wake')
np.savez('none.npz',w0=np.zeros((1344,1)),b0=np.zeros(1),mean=np.zeros(1344),deviation=np.ones(1344))
C=ears.CallDetector(M,'none.npz'); S=C.SEEN
rnd=np.random.default_rng(1)
def wav(f): return (sf.read(f)[0]*32767).astype(np.float32)
fl=sorted(glob.glob('fleurs/dev/*.wav')); tf=sorted(glob.glob('fleurs/test/*.wav'))
R=lambda a:a[rnd.integers(len(a))]
def room(x):
    if rnd.random()<.5: return x
    n=int(16000*rnd.uniform(.05,.35)); h=rnd.standard_normal(n)*np.exp(-np.arange(n)/n*7); h[0]=rnd.uniform(3,12); h/=np.sqrt((h**2).sum())
    return np.convolve(x,h)[:len(x)+800]
def noise(n,real):
    k=rnd.random()
    if k<.3: z=rnd.standard_normal(n)
    elif k<.6: z=np.cumsum(rnd.standard_normal(n)); z-=np.convolve(z,np.ones(400)/400,'same')
    else:
        z=wav(R(real)); z=np.resize(np.roll(z,rnd.integers(len(z))),n)
    return z/(z.std()+1e-6)
def mix(x,real):
    x=x*rnd.uniform(.08,1.0)*9000/(np.abs(x).max()+1)*3
    return np.clip(x+noise(len(x),real)*(x.std()+1)*10**(-rnd.uniform(5,35)/20),-32767,32767)
def pos(f,real,after):
    x=wav(f); e=np.abs(x); idx=np.where(e>e.max()*.06)[0]; x=x[:idx[-1]+1]
    pre=wav(R(after))[:rnd.integers(8000,20000)]*(rnd.random()<.35) if rnd.random()<.6 else np.zeros(rnd.integers(8000,24000))
    gap=np.zeros(rnd.integers(0,4000)); tail=int(rnd.uniform(0,.26)*16000)
    post=wav(R(after)); post=post[4000:4000+tail] if rnd.random()<.45 else np.zeros(tail)
    y=np.concatenate([np.zeros(30000),pre,gap,x,post]); y=mix(room(y),real); y=y[:30000+len(pre)+len(gap)+len(x)+tail]
    return C.features(y)[-S:][None]
def neg(f,real,many):
    y=mix(room(np.concatenate([np.zeros(24000),wav(f),np.zeros(3000)])),real); F=C.features(y)
    at=range(S,len(F)+1); at=list(at) if len(at)<=many else sorted(rnd.choice(list(at),many,replace=False))
    return np.stack([F[i-S:i] for i in at])
split=lambda s,k: sorted(glob.glob(f'wk/{s}-{k}-*.wav'))
def one(job):
    kind,f,real,after,many=job
    global rnd; rnd=np.random.default_rng(abs(hash(job[:2]))%2**32+int(time.time()*1e6)%1000003)
    return pos(f,real,after) if kind else neg(f,real,many)
def build(s,times,real,pool):
    P=split(s,'pos'); N=split(s,'near'); Q=split(s,'sent')
    jobs=[(1,f,real,Q+real,0) for _ in range(times) for f in P]+[(0,f,real,None,14) for _ in range(max(1,times//2)) for f in N+Q]+[(0,f,real,None,30) for f in real[:420]]
    R_=pool.map(one,jobs,chunksize=16)
    return np.concatenate(R_),np.concatenate([np.full(len(r),j[0]) for r,j in zip(R_,jobs)])

def allw(f):
    x=wav(f); y=np.concatenate([np.zeros(24000),x,np.zeros(3000)])
    if f.startswith('wk') or rnd.random()<.5: y=mix(room(y),fl)
    F=C.features(y); return np.stack([F[i-S:i] for i in range(S,len(F)+1)]).astype(np.float16)
if __name__=='__main__':
    import multiprocessing as mp
    t=time.time(); half=len(tf)//2
    with mp.get_context('fork').Pool(4) as pool:
        Xv,yv=build('test',3,tf[half:half+60],pool); print(Xv.shape,yv.mean(),time.time()-t,flush=True)
        Xt,yt=build('train',int(sys.argv[1]),fl+tf[:half],pool); print(Xt.shape,yt.mean(),time.time()-t,flush=True)
    np.savez('wake_data.npz',Xt=Xt.astype(np.float16),yt=yt,Xv=Xv.astype(np.float16),yv=yv)
    half=len(tf)//2
    L=(fl+tf[:half])*2+split('train','near')*2+split('train','sent')*2
    with mp.get_context('fork').Pool(4) as p: X=np.concatenate(p.map(allw,L,chunksize=8))
    print(X.shape); np.save('hard.npy',X)
