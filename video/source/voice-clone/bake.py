import json, re, soundfile as sf, numpy as np
from zv import synth, asr, centroid, sim
from textfix import zv_text
def norm(t):
    t=t.lower().replace('%',' percent').replace('-',' ')
    return re.sub(r"[^a-z0-9 ]"," ",t).split()
def wer1(r,h):
    r,h=norm(r),norm(h); d=list(range(len(h)+1))
    for i in range(1,len(r)+1):
        p=d[:]; d[0]=i
        for j in range(1,len(h)+1): d[j]=min(p[j]+1,d[j-1]+1,p[j-1]+(r[i-1]!=h[j-1]))
    return d[len(h)]/max(1,len(r))
def score_wer(step,h): return min(wer1(step['caption'],h), wer1(step['tts'],h))
PT={"p_primarily":"So, primarily earlier it was not a demand forecasting, it was more of a guess work that is what we could see.",
    "p_asisaid":"So, as I said it was not a supply problem because the accuracy rate of over sales was only fifty-one percent."}
PT["p_combo"]=PT["p_primarily"]+" "+PT["p_asisaid"]
EXCL={"p_primarily":(18.3,),"p_asisaid":(53.5,),"p_combo":(18.3,53.5)}
if __name__=="__main__":
    st=json.load(open("../script.json"))["steps"]; test=[3,11,15,22]
    for name,pt in PT.items():
        c=centroid(EXCL[name]); W=[];S=[];R=[]
        for i in test:
            for run in range(3):
                x,sr=synth(zv_text(st[i]['tts']),f"prompts/{name}.wav",pt)
                h=asr(x,sr); W.append(score_wer(st[i],h)); S.append(sim(x,sr,c)); R.append(len(norm(st[i]['tts']))/(len(x)/sr)*60)
        print(f"{name:12} meanWER={np.mean(W):.3f} medWER={np.median(W):.3f} worst={max(W):.2f} sim={np.mean(S):.3f}  rate={np.mean(R):.0f} wpm",flush=True)
