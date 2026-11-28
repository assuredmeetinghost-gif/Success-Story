import sherpa_onnx, soundfile as sf, numpy as np, json
cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model="spk.onnx", num_threads=4)
ex = sherpa_onnx.SpeakerEmbeddingExtractor(cfg)
def emb(x, sr=16000):
    s = ex.create_stream(); s.accept_waveform(sr, x); s.input_finished()
    e = np.array(ex.compute(s)); return e/np.linalg.norm(e)
if __name__=="__main__":
    a,_=sf.read("user16k.wav",dtype="float32"); segs=json.load(open("asr.json"))
    E=[]
    for g in segs:
        x=a[int(g['start']*16000):int(g['end']*16000)]
        E.append(emb(x) if len(x)>16000*1.5 else None)
    valid=[e for e in E if e is not None]; c=np.mean(valid,0); c/=np.linalg.norm(c)
    # also measure noise/SNR per segment
    for g,e in zip(segs,E):
        x=a[int(g['start']*16000):int(g['end']*16000)]
        fr=x[:len(x)//400*400].reshape(-1,400); rms=20*np.log10(np.sqrt((fr**2).mean(1))+1e-9)
        snr=np.percentile(rms,90)-np.percentile(rms,10)
        print(f"[{g['start']:6.1f}-{g['end']:6.1f}] sim={'%.3f'%float(e@c) if e is not None else '  -  '} dyn={snr:4.1f}dB  {g['text'][:70]}")
