import json, re, glob, sys, hashlib, numpy as np, soundfile as sf
from zv import asr, centroid, sim
from textfix import zv_text
from bake import EXCL, score_wer, norm
st=json.load(open("../script.json"))["steps"]; c=centroid(EXCL["p_combo"]); SPEEDS={6:0.85}
def variants(x,sr):
    pad=np.zeros(int(0.3*sr),np.float32)
    yield x
    yield np.concatenate([pad,x,pad])
    yield np.concatenate([pad,x*0.7,pad])
ONLY=set(int(x) for x in sys.argv[1].split(",")) if len(sys.argv)>1 else None
REQ={12:["data"],14:["supply chain"],18:["stabiliz"],22:["35","average"],23:["175","assuming"]}
prev={r["step"]:r for r in json.load(open("takes/rescored.json"))} if ONLY else {}
out=[]
for i,s in enumerate(st):
    if ONLY is not None and i not in ONLY: out.append(prev[i]); continue
    t=zv_text(s['tts']); key=f"takes/{i:02d}_{hashlib.md5((t+str(SPEEDS.get(i,0.95))).encode()).hexdigest()[:6]}_"
    nums=re.findall(r"\d+(?:\.\d+)?", s['caption']); C=[]
    for f in sorted(glob.glob(key+"*.wav")):
        x,sr=sf.read(f,dtype="float32"); H=[asr(v,sr) for v in variants(x,sr)]
        W=[score_wer(s,h) for h in H]; M=[any(n not in re.findall(r"\d+(?:\.\d+)?",h) for n in nums) for h in H]
        sm=sim(x,sr,c); wpm=len(norm(s['tts']))/(len(x)/sr)*60
        req=REQ.get(i,[]); rmiss=sum(any(k not in h.lower() for k in req) for h in H)
        pen=0.5*rmiss + float(np.mean(W)) + 0.3*float(np.mean(M)) + max(0,(1-sm)-0.08)*2 + (0.15 if wpm<115 or wpm>185 else 0)
        C.append(dict(file=f,rmiss=rmiss,pen=round(pen,3),wers=[round(w,2) for w in W],miss=sum(M),sim=round(sm,3),wpm=round(wpm),asr=H))
    b=min(C,key=lambda d:d['pen']); out.append(dict(step=i,text=s['caption'],best=b,cands=C))
    print(f"{i:2d} n={len(C)} best pen={b['pen']:.3f} rmiss={b['rmiss']} wers={b['wers']} miss={b['miss']} sim={b['sim']} | {b['asr'][0][:85]}",flush=True)
json.dump(out,open("takes/rescored.json","w"),indent=1)
json.dump([o['best']['file'] for o in out],open("takes/selected.json","w"),indent=1)
