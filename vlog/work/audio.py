import numpy as np, soundfile as sf, json, subprocess
from scipy import signal
SR=48000; tl=json.load(open("timeline.json")); N=int((tl["total"]+1)*SR)
rng=np.random.default_rng(7)
def env(n,a,d): 
    t=np.arange(n)/SR; return np.exp(-t/d)*np.minimum(1,t/max(a,1e-4))
def kick(): 
    n=int(.28*SR); t=np.arange(n)/SR; f=45+110*np.exp(-t*28); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*11)
def clap():
    n=int(.2*SR); x=rng.standard_normal(n); b,a=signal.butter(2,[1200,5500],'band',fs=SR); return signal.lfilter(b,a,x)*np.exp(-np.arange(n)/SR*28)*.6
def hat(o=False):
    n=int((.18 if o else .05)*SR); x=rng.standard_normal(n); b,a=signal.butter(2,7000,'high',fs=SR); return signal.lfilter(b,a,x)*np.exp(-np.arange(n)/SR*(22 if o else 70))*.25
def note(f,d,kind="pl"):
    n=int(d*SR); t=np.arange(n)/SR
    if kind=="bass":
        x=signal.sawtooth(2*np.pi*f*t)*.6+np.sin(2*np.pi*f*t); b,a=signal.butter(2,450,'low',fs=SR); x=signal.lfilter(b,a,x); return x*np.exp(-t*7)*np.minimum(1,t/.004)
    x=np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*2*f*t)+.2*signal.square(2*np.pi*f*t); return x*np.exp(-t*9)*np.minimum(1,t/.003)*.5
def put(buf,x,t,g=1.0):
    i=int(t*SR)
    if i<0: x=x[-i:]; i=0
    e=min(len(buf),i+len(x)); 
    if e>i: buf[i:e]+=x[:e-i]*g
# ---- music (120 bpm, Am F C G)
BPM=120; beat=60/BPM; M=np.zeros(N)
chords=[(57,[57,60,64]),(53,[53,57,60]),(48,[48,52,55]),(55,[55,59,62])]
mf=lambda m:440*2**((m-69)/12)
bars=int(tl["total"]/(4*beat))+2
def lvl(b):
    if b==0: return 1
    if b<=4: return 2
    if 13<=b<=14: return 5
    if 25<=b<=28: return 4
    if b>=bars-2: return 6
    return 3
for b in range(bars):
    L=lvl(b); t0=b*4*beat; root,ch=chords[b%4]
    for k in range(4):
        tb=t0+k*beat
        if L in(1,2,3,5,6) and (L!=5 or k%2==0): put(M,kick(),tb,1.0 if L!=5 else .6)
        if L in(2,3,6) and k in(1,3): put(M,clap(),tb,1.0)
        if L in(1,2,3,4,6):
            put(M,hat(),tb,.9); put(M,hat(k%2==1),tb+beat/2,.8)
        if L>=2 and L!=4:
            put(M,note(mf(root-12),beat/2*.9,"bass"),tb,.9)
            if L in (3,6): put(M,note(mf(root-12+(12 if k%2 else 0)),beat/2*.9,"bass"),tb+beat/2,.7)
        if L in(3,4,5,6):
            for j,m in enumerate(ch+[ch[1]+12]):
                put(M,note(mf(m+12),beat/4,"pl"),tb+j*beat/4+ (beat/2 if k%2 else 0),.35)
M/=np.max(np.abs(M))+1e-9; M*=0.55
# ---- sfx
def whoosh(d=.45):
    n=int(d*SR); x=rng.standard_normal(n); t=np.arange(n)/SR
    out=np.zeros(n)
    for fc in np.linspace(300,5000,12):
        pass
    b,a=signal.butter(2,[400,4500],'band',fs=SR); x=signal.lfilter(b,a,x)
    e=np.sin(np.pi*np.clip(t/d,0,1)**1.8)**2; return x*e*.9
def pop():
    n=int(.09*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*np.cumsum(500+900*(t/.09))/SR)*np.exp(-t*45)*.9
def ding():
    n=int(.6*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*1318*t)+.4*np.sin(2*np.pi*1975*t))*np.exp(-t*7)*.5
def boom():
    n=int(1.0*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*(40+60*np.exp(-t*12))*t)*np.exp(-t*4.5)*1.1+signal.lfilter(*signal.butter(2,800,'low',fs=SR),rng.standard_normal(n))*np.exp(-t*20)*.4)
def click():
    n=int(.12*SR); t=np.arange(n)/SR; x=rng.standard_normal(n)*np.exp(-t*220)+np.sin(2*np.pi*1800*t)*np.exp(-t*120)*.5; return x*.6
def scratch():
    n=int(.4*SR); t=np.arange(n)/SR; f=1800-1500*(t/.4); x=signal.sawtooth(2*np.pi*np.cumsum(f)/SR)*.5+rng.standard_normal(n)*.3
    b,a=signal.butter(2,[500,5000],'band',fs=SR); return signal.lfilter(b,a,x)*np.sin(np.pi*np.clip(t/.4,0,1))**.5*.7
S={"whoosh":(whoosh(.45),-.33),"whoosh_s":(whoosh(.25)*.6,0),"pop":(pop(),0),"ding":(ding(),0),"boom":(boom(),0),"click":(click(),0),"scratch":(scratch(),0)}
X=np.zeros(N)
for t,k,g in tl["sfx"]:
    x,off=S[k]; put(X,x,t+off,g)
# ---- voice + ducking
v,_=sf.read("voice.wav"); V=np.zeros(N); V[:len(v)]=v.mean(axis=1) if v.ndim>1 else v
w=int(.03*SR); r=np.sqrt(np.convolve(V**2,np.ones(w)/w,'same'))
act=(20*np.log10(r+1e-9)>-40).astype(float)
act=np.convolve(act,np.ones(int(.25*SR))/(.25*SR),'same'); act=np.clip(act*3,0,1)
sm=np.zeros(N); a_att=1-np.exp(-1/(.03*SR)); a_rel=1-np.exp(-1/(.35*SR)); s=0.0
for i in range(0,N,1):
    tgt=act[i]; s+= (tgt-s)*(a_att if tgt>s else a_rel); sm[i]=s
duck=10**((-11*sm)/20)
mix=V*1.0+M*duck+X*.8
mix=np.stack([mix,mix],1)
sf.write("mix_raw.wav",mix.astype('float32'),SR)
sf.write("music_only.wav",np.stack([M,M],1).astype('float32'),SR)
print("peak",np.abs(mix).max())
