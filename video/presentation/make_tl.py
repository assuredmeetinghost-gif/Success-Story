"""story.json + vo/selected.json -> voice.wav + tl.json (presentation: slides, click builds, laser events)"""
import json, os, hashlib, numpy as np, soundfile as sf
D = os.path.dirname(os.path.abspath(__file__)); SID = int(os.environ.get("SID", 6))
LEAD, FADE = 1.0, .35
beats = json.load(open(f"{D}/story.json"))["beats"]; sel = json.load(open(f"{D}/vo/selected.json"))
def squeeze(x, sr, maxgap=0.8, keep=0.6):
    hop = int(.01 * sr); n = len(x) // hop; db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    q = db < db.max() - 45; out = []; i = 0; last = 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * .01 > maxgap and i > 5 and j < n - 5:
                out.append(x[last:i * hop + int(keep / 2 * sr)]); last = j * hop - int(keep / 2 * sr)
            i = j
        else: i += 1
    out.append(x[last:]); return np.concatenate(out)
clips = []
for i, b in enumerate(beats):
    key = hashlib.md5((b["say"] + str(SID)).encode()).hexdigest()[:8]
    assert sel[str(i)]["key"] == key, f"beat {i}: stale take, run gen_vo.py"
    x, sr = sf.read(sel[str(i)]["file"], dtype="float32"); clips.append(squeeze(x, sr))
SR = sr; t = LEAD; starts = []; track = [np.zeros(int(LEAD * SR), np.float32)]
for x, b in zip(clips, beats):
    starts.append(t); track += [x, np.zeros(int(b["pause"] * SR), np.float32)]; t += len(x) / SR + b["pause"]
total = t; sf.write(f"{D}/voice.wav", np.concatenate(track), SR)
durs = [len(x) / SR for x in clips]
scenes = []
for i, b in enumerate(beats):
    if not scenes or scenes[-1]["name"] != b["scene"]:
        tin = starts[i] - FADE - .3
        if scenes:
            gap = starts[i] - (starts[i - 1] + durs[i - 1]); assert gap >= FADE + .45, f"pause before slide {b['scene']} too short ({gap:.2f}s)"
            scenes[-1]["out"] = tin
        scenes.append({"name": b["scene"], "in": 0.0 if not scenes else tin})
scenes[0]["first"] = True; scenes[-1]["out"] = total + 5
cues, laser = {}, []
for i, b in enumerate(beats):
    k = 0
    for c in b["cue"]:
        name, anchor, pre = c, None, 0.0
        if "@" in c: name, rest = c.split("@"); anchor, pre = rest.split("^"); pre = float(pre)
        if anchor:
            idx = b["say"].lower().index(anchor.lower()); tt = max(starts[i], starts[i] + durs[i] * idx / len(b["say"]) - pre)
        else: tt = starts[i] + (0.0 if name.startswith("b.") else .25)
        if name.startswith("laser."):
            tg = name[6:]; laser.append({"t": round(tt, 3), "target": None if tg == "off" else tg})
        else: cues[name] = {"t": round(tt, 3)}
for s in scenes[1:]:
    laser.append({"t": round(s["in"] - .05, 3), "target": None})          # pointer down before every slide change
laser.sort(key=lambda e: e["t"])
json.dump({"total": round(total, 3), "scenes": scenes, "cues": cues, "laser": laser, "starts": starts, "durs": durs, "sid": SID},
          open(f"{D}/tl.json", "w"), indent=1)
print(f"beats {len(beats)} | total {total:.1f}s ({int(total // 60)}:{total % 60:04.1f}) | slides " + ", ".join(f"{s['name']}@{s['in']:.1f}" for s in scenes) + f" | laser events {len(laser)}")
