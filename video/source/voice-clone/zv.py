import sherpa_onnx, soundfile as sf, numpy as np, json, re, sys, os
Z="sherpa-onnx-zipvoice-distill-int8-zh-en-emilia/"
_tts={}
def tts(dec="int8"):
    if dec not in _tts:
        decoder = Z+"decoder.int8.onnx" if dec=="int8" else "sherpa-onnx-zipvoice-distill-zh-en-emilia/fm_decoder.onnx"
        mc=sherpa_onnx.OfflineTtsModelConfig(zipvoice=sherpa_onnx.OfflineTtsZipvoiceModelConfig(
            tokens=Z+"tokens.txt", encoder=Z+"encoder.int8.onnx", decoder=decoder, vocoder="vocos.onnx",
            lexicon=Z+"lexicon.txt,lexicon-en-us.txt,custom-lexicon.txt"), num_threads=4, provider="cpu")
        cfg=sherpa_onnx.OfflineTtsConfig(model=mc); assert cfg.validate()
        _tts[dec]=sherpa_onnx.OfflineTts(cfg)
    return _tts[dec]
def synth(text, pw, ptext, steps=4, speed=1.0, dec="int8", min_chars="30"):
    p,sr=sf.read(pw,dtype="float32")
    g=sherpa_onnx.GenerationConfig()
    g.reference_audio=p; g.reference_sample_rate=sr; g.reference_text=ptext; g.num_steps=steps; g.speed=speed
    g.extra["min_char_in_sentence"]=min_chars
    a=tts(dec).generate(text, g)
    return np.array(a.samples,dtype=np.float32), a.sample_rate
_asr=None
def asr(x, sr):
    global _asr
    if _asr is None:
        M="sherpa-onnx-whisper-small.en/small.en-"
        _asr=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+"encoder.int8.onnx",decoder=M+"decoder.int8.onnx",tokens=M+"tokens.txt",language="en",num_threads=4)
    if sr!=16000:
        import math
        x=np.interp(np.arange(0,len(x),sr/16000),np.arange(len(x)),x).astype(np.float32)
    s=_asr.create_stream(); s.accept_waveform(16000,x); _asr.decode_stream(s); return s.result.text.strip()
def norm(t): return re.sub(r"[^a-z0-9 ]"," ",t.lower().replace("-"," ")).split()
def wer(ref,hyp):
    r,h=norm(ref),norm(hyp); d=list(range(len(h)+1))
    for i in range(1,len(r)+1):
        p=d[:]; d[0]=i
        for j in range(1,len(h)+1): d[j]=min(p[j]+1,d[j-1]+1,p[j-1]+(r[i-1]!=h[j-1]))
    return d[len(h)]/max(1,len(r))
from spk import emb
def centroid(exclude=()):
    a,_=sf.read("user16k.wav",dtype="float32"); segs=json.load(open("asr.json")); E=[]
    for g in segs:
        if g['end']-g['start']<2 or any(abs(g['start']-e)<1 for e in exclude): continue
        E.append(emb(a[int(g['start']*16000):int(g['end']*16000)]))
    c=np.mean(E,0); return c/np.linalg.norm(c)
def sim(x,sr,c):
    if sr!=16000: x=np.interp(np.arange(0,len(x),sr/16000),np.arange(len(x)),x).astype(np.float32)
    return float(emb(x)@c)
