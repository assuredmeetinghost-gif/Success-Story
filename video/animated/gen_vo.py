"""Pick one clean, naturally paced narration take per beat (best-of-N with adaptive speed) -> vo/selected.json"""
import json, os, re, sys, hashlib, numpy as np, soundfile as sf, librosa
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.abspath(f"{D}/../tts2")); sys.path.insert(0, os.path.abspath(f"{D}/../vc"))
from st import say
os.chdir(f"{D}/../vc"); from zv import asr
SID = int(os.environ.get("SID", 6)); BASE = float(os.environ.get("SPEED", 0.86))
B = json.load(open(f"{D}/story.json"))["beats"]; os.makedirs(f"{D}/vo", exist_ok=True)
sel_path = f"{D}/vo/selected.json"; sel = json.load(open(sel_path)) if os.path.exists(sel_path) else {}
def norm(t, join):
    t = t.lower().replace("%", " percent").replace("...", " ")
    t = t.replace("-", "" if join else " ")
    return re.sub(r"[^a-z0-9. ]", " ", t).replace(". ", " ").rstrip(".").split()
def wer(r, h):
    best = 9
    for j in (0, 1):
        R, H = norm(r, j), norm(h, j); d = list(range(len(H) + 1))
        for i in range(1, len(R) + 1):
            p = d[:]; d[0] = i
            for k in range(1, len(H) + 1): d[k] = min(p[k] + 1, d[k - 1] + 1, p[k - 1] + (R[i - 1] != H[k - 1]))
        best = min(best, d[len(H)] / max(1, len(R)))
    return best
def trim(a, sr, thr=0.003, pad=0.06):
    i = np.where(np.abs(a) > thr)[0]; a = a[max(0, i[0] - int(pad * sr)): min(len(a), i[-1] + int(pad * sr))].copy()
    fi, fo = int(.008 * sr), int(.04 * sr); a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)); return a
def num_gap(b, x, sr):
    """longest silence inside the spoken 'one hundred and seventy-five' span (char-fraction estimate)"""
    t = b["say"].lower()
    if "hundred" not in t: return 0.0
    i0 = t.index("one hundred") if "one hundred" in t else t.index("hundred"); i1 = t.index("million", i0) + 7
    a0, a1 = int(len(x) * (i0 / len(t) - .04)), int(len(x) * min(1, i1 / len(t) + .03))
    seg = x[a0:a1]; hop = int(.01 * sr); n = len(seg) // hop
    db = 20 * np.log10(np.sqrt((seg[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9); q = db < db.max() - 35
    best = run = 0
    for v in q[3:-3]: run = run + 1 if v else 0; best = max(best, run)
    return best * .01
def score(b, x, sr):
    y = librosa.resample(x, orig_sr=sr, target_sr=16000); pad = np.zeros(4800, np.float32)
    H = [asr(y, 16000), asr(np.concatenate([pad, y, pad]), 16000)]
    refs = [b["say"], b.get("cap", b["say"])]
    w = max(min(wer(r, h) for r in refs) for h in H)            # worst pass, best reference
    nums = re.findall(r"\d+(?:\.\d+)?", b.get("cap", b["say"]))
    miss = sum(n not in re.findall(r"\d+(?:\.\d+)?", h) for n in nums for h in H)
    wpm = len(b["say"].split()) / (len(x) / sr) * 60
    return w, miss, wpm, H
FORCE = set(int(x) for x in os.environ.get("FORCE", "").split(",") if x)
for i, b in enumerate(B):
    key = hashlib.md5((b["say"] + str(SID)).encode()).hexdigest()[:8]
    if i not in FORCE and sel.get(str(i), {}).get("key") == key and os.path.exists(sel[str(i)]["file"]): continue
    if FORCE and i not in FORCE: continue
    short = len(b["say"].split()) <= 9
    hi = 160 if short else (156 if i in FORCE else 172)
    cands = []; sp = BASE
    for k in range(8):
        x, sr = say(b["say"], sid=SID, speed=sp); x = trim(x, sr)
        w, miss, wpm, H = score(b, x, sr)
        f = f"{D}/vo/{i:02d}_{key}_{k}.wav"; sf.write(f, x, sr)
        ng = num_gap(b, x, sr)
        pen = w + 0.5 * miss + max(0, wpm - hi) / 40 + max(0, 105 - wpm) / 40 + (0.5 if ng > .12 else 0)
        cands.append(dict(file=f, w=round(w, 3), miss=miss, wpm=round(wpm), speed=round(sp, 2), pen=round(pen, 3), numgap=round(ng, 2), asr=H[0]))
        if w <= (0 if i in FORCE else .1) and not miss and 105 <= wpm <= hi and ng <= .12: break
        if wpm > hi: sp = max(0.55, sp - 0.07)
        if len(b["say"].split()) <= 2 and len(x) / sr < 0.55: sp = max(0.55, sp - 0.1)
    best = min(cands, key=lambda c: c["pen"])
    sel[str(i)] = dict(key=key, **best); json.dump(sel, open(sel_path, "w"), indent=1)
    print(f"{i:2d} takes={len(cands)} speed={best['speed']} wer={best['w']} miss={best['miss']} wpm={best['wpm']} | {best['asr'][:80]}", flush=True)
