"""Step 1. Endless made voices that call his name, say similar words, or say ordinary sentences. Stop it when there are enough.

Run a few at once, from a folder that holds models/ and fleurs/{train.tsv,dev,test}: python voices.py NUMBER 0
"""
import os,sys,random,copy,numpy as np,soundfile as sf,re
k=int(sys.argv[1]); os.environ["POLYG2P_DATA"]="models/voice/frontend/polyg2p_data"; os.environ["OMP_NUM_THREADS"]="1"
import onnxruntime as ort
_o=ort.InferenceSession.__init__
def _one(self,path,sess_options=None,*a,**k):
    sess_options=sess_options or ort.SessionOptions(); sess_options.intra_op_num_threads=1; sess_options.inter_op_num_threads=1
    return _o(self,path,sess_options,*a,**k)
ort.InferenceSession.__init__=_one
from blue_onnx import BlueTTS,load_voice_style
import blue_onnx, inspect
kw={}
e=BlueTTS(onnx_dir="models/voice/onnx",style_json="models/voice/voices/david.json",**({'threads':1} if 'threads' in inspect.signature(BlueTTS).parameters else {}))
from scipy.signal import resample_poly
V="maya noa lily adam daniel tamar shira yael emma david jonathan michael ariel".split(); T=["ethan","sara"]
S={v:load_voice_style([f"models/voice/voices/{v}.json"]) for v in V+T}
NAME=["dˈeʔus"]*6+["dˈeus"]*4+["deʔˈus"]*2+["dˈaʔus"]
PRE=["","","","","hˈej ","hˈaj ","hˈej ","ʔahlˈan ","tov ","bˈokeʁ tˈov ","ʃalˈom ","tagˈid ","tiʃmˈa ","ʔokˈej "]
POST=["",".","!","?",", mˈa haʃaʔˈa?",", bˈo","... tiftˈaχ lˈi","  taʔazˈoʁ lˈi",", ʔatˈa ʃˈam?",", mˈa koʁˈe"]
NEAR="לאוס,כאוס,האוס,דיוס,נאום,דאגה,דואס,באוס,אוסף,די אוסקר,דוס,ראו,דאון,זאוס,פאוס,דעות,דה אוסי,טאוס,דיון,דאו ג'ונס,האוסף,פדאוס,נאוס,דרוס,דע עוד,תאוצה,דיאוס,מוס,לאונרדו,הדאוס שלי,בלוז,דיוק,יאוש,דברים,דאודורנט,אוטובוס,קקטוס,די כבר,ידיעות,דעה אחת,דע לך,דוח,עד אוסטרליה,דואר".split(",")
SENT=[l.rstrip("\n").split("\t")[2] for l in open("fleurs/train.tsv")]
rnd=random.Random(k+100*int(sys.argv[2])); np.random.seed(k)
n=int(sys.argv[2])
while True:
    test=rnd.random()<.12; pool=T if test else V
    a,b=rnd.choice(pool),rnd.choice(pool); w=rnd.random(); st=copy.copy(S[a])
    for p in ("ttl","dp"): setattr(st,p,(w*getattr(S[a],p)+(1-w)*getattr(S[b],p)).astype(np.float32))
    r=rnd.random()
    sp=rnd.uniform(.8,1.35)
    try:
        if r<.55:
            kind="pos"; pre,name=rnd.choice(PRE),rnd.choice(NAME); post=rnd.choice(POST)
            # The name must end the clip: what follows is another clip, glued on in training.
            x,sr=e.synthesize("<he>"+pre+name+rnd.choice(["",".","!","?",","])+"</he>",lang="he",style=st,speed=sp,text_is_phonemes=True)
        elif r<.8:
            kind="near"; x,sr=e.synthesize(rnd.choice(["","","היי ","שלום ","זה "])+rnd.choice(NEAR)+rnd.choice(["","."," יפה"," שלי"]),lang="he",style=st,speed=sp)
        else:
            kind="sent"; x,sr=e.synthesize(rnd.choice(SENT)[:90],lang="he",style=st,speed=sp)
    except Exception as ex: print(ex); continue
    p=rnd.uniform(.88,1.14); down=int(44100*p)//100
    x=resample_poly(x,160,down)
    sf.write(f"wk/{'test' if test else 'train'}-{kind}-{k}-{n}.wav",np.clip(x,-1,1),16000); n+=1
