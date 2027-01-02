"""Step 3. Learns, looks for the sounds that fool it, and learns those too."""
import os,sys,numpy as np,time
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import roc_auc_score
d=np.load('wake_data.npz'); Xt,yt,Xv,yv=[d[k].astype(np.float32) for k in ('Xt','yt','Xv','yv')]
Xt=Xt.reshape(len(Xt),-1); Xv=Xv.reshape(len(Xv),-1); H=np.load('hard.npy'); H=H.reshape(len(H),-1); m,s=Xt.mean(0),Xt.std(0)+1e-3
P=np.where(yt==1)[0]; I=np.r_[np.arange(len(yt)),np.repeat(P,3)]
c=MLPClassifier((96,48),alpha=3.0,batch_size=256,learning_rate_init=5e-4,max_iter=1,warm_start=True,random_state=0)
import warnings; warnings.filterwarnings('ignore')
best=-1; t=time.time(); A=(Xt-m)/s; B=(Xv-m)/s; rg=np.random.default_rng(0)
for e in range(12):
    if e in (2,5,8):
        q=np.concatenate([c.predict_proba((H[i:i+20000].astype(np.float32)-m)/s)[:,1] for i in range(0,len(H),20000)]); k=np.argsort(-q)[:9000]; print('hard>.5',int((q>.5).sum()),'of',len(q)); A=np.r_[A,(H[k].astype(np.float32)-m)/s]; yt=np.r_[yt,np.zeros(len(k))]; I=np.r_[np.arange(len(yt)),np.repeat(P,5)]
    c.fit(A[I]+rg.normal(0,.25,(len(I),A.shape[1])).astype(np.float32),yt[I])
    p=c.predict_proba(B)[:,1]; q=p[yv==1]; n=p[yv==0]
    sc=np.mean(q>np.quantile(n,.9985))
    print(e,round(roc_auc_score(yv,p),4),'recall@',[(th,round(float((q>th).mean()),3),round(float((n>th).mean()),4)) for th in (.12,.3,.5,.9)],round(float(sc),3),round(time.time()-t))
    if e>=9 and sc>=best:
        best=sc; np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../body/call.npz'),mean=m.astype(np.float32),deviation=s.astype(np.float32),**{f'w{i}':w.astype(np.float32) for i,w in enumerate(c.coefs_)},**{f'b{i}':w.astype(np.float32) for i,w in enumerate(c.intercepts_)})
