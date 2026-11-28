import json, os, sys, glob, re, soundfile as sf, numpy as np, hashlib
from zv import synth, asr, centroid, sim
from textfix import zv_text
from bake import PT, EXCL, score_wer, norm
N=int(sys.argv[1]) if len(sys.argv)>1 else 5; SPEED=0.95; P="p_combo"
ONLY=set(int(x) for x in sys.argv[2].split(",")) if len(sys.argv)>2 else None
SPEEDS={6:0.85}
st=json.load(open("../script.json"))["steps"]; c=centroid(EXCL[P])
os.makedirs("takes",exist_ok=True); report=json.load(open('takes/report.json')) if ONLY else []
for i,s in enumerate(st):
    if ONLY is not None and i not in ONLY: continue
    t=zv_text(s['tts']); cands=[]
    key=f"takes/{i:02d}_{hashlib.md5((t+str(SPEEDS.get(i,SPEED))).encode()).hexdigest()[:6]}_"
    have=len(glob.glob(key+"*.wav"))
    nums=re.findall(r"\d+(?:\.\d+)?", s['caption'])
    for r in range(max(N,have)):
        f=f"{key}{r}.wav"
        if os.path.exists(f): x,sr=sf.read(f,dtype="float32")
        else: x,sr=synth(t,f"prompts/{P}.wav",PT[P],speed=SPEEDS.get(i,SPEED)); sf.write(f,x,sr)
        h=asr(x,sr); w=score_wer(s,h); sm=sim(x,sr,c); wpm=len(norm(s['tts']))/(len(x)/sr)*60
        # longest internal pause (hallucinated gaps / stalls)
        fr=x[:len(x)//480*480].reshape(-1,480); quiet=(np.sqrt((fr**2).mean(1))<0.01)
        run=mx=0
        for q in quiet[5:-5]: run=run+1 if q else 0; mx=max(mx,run)
        gap=mx*0.02; peak=float(np.abs(x).max())
        miss=[n for n in nums if n not in re.findall(r'\d+(?:\.\d+)?', h)]
        pen=(0.6 if miss else 0) + w + max(0,(1-sm)-0.08)*2 + (0.15 if wpm<115 or wpm>185 else 0) + (0.2 if gap>1.0 else 0) + (0.1 if peak>0.99 else 0)
        cands.append(dict(file=f,miss=miss,wer=round(w,3),sim=round(sm,3),wpm=round(wpm),gap=round(gap,2),peak=round(peak,3),pen=round(pen,3),asr=h))
    best=min(cands,key=lambda d:d['pen'])
    report=[r for r in report if r['step']!=i]+[dict(step=i,text=s['caption'],best=best,cands=cands)]; report.sort(key=lambda r:r['step'])
    print(f"{i:2d} best wer={best['wer']:.2f} sim={best['sim']:.3f} wpm={best['wpm']} gap={best['gap']} | worst wer={max(c_['wer'] for c_ in cands):.2f} | {best['asr'][:80]}",flush=True)
    json.dump(report,open("takes/report.json","w"),indent=1)
