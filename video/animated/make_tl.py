"""story.json -> per-beat narration (Supertonic) + timeline tl.json + voice.wav"""
import json, os, sys, hashlib, numpy as np, soundfile as sf
sys.path.insert(0, os.path.abspath("../tts2"))
from st import say
D = os.path.dirname(os.path.abspath(__file__))
SID = int(os.environ.get("SID", 6)); SPEED = float(os.environ.get("SPEED", 0.92))
LEAD, TRANS = 1.7, 0.9
beats = json.load(open(f"{D}/story.json"))["beats"]
os.makedirs(f"{D}/vo", exist_ok=True)
def trim(a, sr, thr=0.003, pad=0.06):
    i = np.where(np.abs(a) > thr)[0]
    if not len(i): return a
    a = a[max(0, i[0] - int(pad * sr)): min(len(a), i[-1] + int(pad * sr))].copy()
    fi, fo = int(.008 * sr), int(.04 * sr)
    a[:fi] *= np.linspace(0, 1, fi); a[-fo:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))
    return a
def squeeze(x, sr, maxgap=0.9, keep=0.72):
    """shorten silences inside a take that are longer than maxgap (TTS hesitations) to `keep` seconds"""
    hop = int(.01 * sr); n = len(x) // hop; db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    q = db < db.max() - 45; out = []; i = 0; last = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * .01 > maxgap and i > 5 and j < n - 5:
                cut0 = i * hop + int(keep / 2 * sr); cut1 = j * hop - int(keep / 2 * sr)
                out.append(x[last:cut0]); last = cut1
            i = j
        else: i += 1
    out.append(x[last:]); return np.concatenate(out)
clips = []
sel = json.load(open(f"{D}/vo/selected.json"))
for i, b in enumerate(beats):
    key = hashlib.md5((b["say"] + str(SID)).encode()).hexdigest()[:8]
    assert sel[str(i)]["key"] == key, f"beat {i}: selected take is stale, run gen_vo.py"
    f = sel[str(i)]["file"]; x, sr = sf.read(f, dtype="float32"); clips.append((f, squeeze(x, sr), sr))
SR = clips[0][2]
t = LEAD; starts = []; track = [np.zeros(int(LEAD * SR), np.float32)]
for (f, x, sr), b in zip(clips, beats):
    starts.append(t); track += [x, np.zeros(int(b["pause"] * SR), np.float32)]; t += len(x) / SR + b["pause"]
total = t
voice = np.concatenate(track); sf.write(f"{D}/voice.wav", voice, SR)
scenes = []
for i, b in enumerate(beats):
    if not scenes or scenes[-1]["name"] != b["scene"]:
        if scenes:
            gap = starts[i] - (starts[i-1] + len(clips[i-1][1]) / SR)
            assert gap >= TRANS + .25, f"pause before scene {b['scene']} too short: {gap:.2f}"
            scenes[-1]["out"] = starts[i] - TRANS - .2
        scenes.append({"name": b["scene"], "in": (starts[i] - TRANS - .2) if scenes else 0.0})
scenes[-1]["out"] = total + 5; scenes[0]["first"] = True; scenes[-1]["last"] = True
cues = {}; beat_of = {}
for i, b in enumerate(beats):
    d = len(clips[i][1]) / SR; k = 0
    for c in b["cue"]:
        name, anchor, pre = c, None, 0.0
        if "@" in c:
            name, rest = c.split("@"); anchor, pre = rest.split("^"); pre = float(pre)
        if anchor:
            idx = b["say"].lower().index(anchor.lower()); t = starts[i] + d * idx / len(b["say"]) - pre
            t = max(starts[i], t)
        elif name in ("diag.all", "imp.delta", "sol.credits", "imp.avg"): t = starts[i] + .4
        else: t = starts[i] + .25 * k; k += 1
        cues[name] = {"t": round(t, 3), "d": round(d - (t - starts[i]), 3) if anchor else round(d, 3)}; beat_of[name] = i
tl = {"total": round(total, 3), "scenes": scenes, "cues": cues, "starts": starts, "beat_of": beat_of, "durs": [len(c[1]) / SR for c in clips], "sr": SR, "sid": SID, "speed": SPEED}
json.dump(tl, open(f"{D}/tl.json", "w"), indent=1)
print(f"beats {len(beats)} | total {total:.1f}s ({int(total//60)}:{total%60:04.1f}) | scenes " + ", ".join(f"{s['name']}@{s['in']:.1f}" for s in scenes))
