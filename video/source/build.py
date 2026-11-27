"""Build a narrated video from deck.pptx + script.json.

Usage: python build.py [voice] [speed] [outname]
Run with the TTS venv python (has kokoro_onnx, soundfile, numpy). python-pptx is imported from system python via subprocess.
"""
import json, os, subprocess, sys, hashlib, shutil
import numpy as np, soundfile as sf

D = os.path.dirname(os.path.abspath(__file__))
VOICE = sys.argv[1] if len(sys.argv) > 1 else "bm_george"
SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
OUT = sys.argv[3] if len(sys.argv) > 3 else "meridian_video"
W, H, FPS = 1920, 1080, 30
SR = 24000
T_BUILD, T_SLIDE = 0.35, 0.7       # crossfade seconds: within a slide / between slides
LEAD_IN, TAIL = 0.8, 0.0           # silence before first word; extra hold handled by last pause

script = json.load(open(f"{D}/script.json"))["steps"]
fr_dir, au_dir, out_dir = f"{D}/build/frames", f"{D}/build/audio/{VOICE}_{SPEED}", f"{D}/out"
for p in (fr_dir, au_dir, out_dir): os.makedirs(p, exist_ok=True)

# ---------- 1. frames (one per unique slide/show state), rendered by LibreOffice from the real deck ----------
RENDER = r'''
import sys, json
from pptx import Presentation
src, dst, slide_no, show = sys.argv[1], sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[4])
p = Presentation(src)
lst = p.slides._sldIdLst
ids = list(lst)
for i, sid in enumerate(ids, 1):
    if i != slide_no: lst.remove(sid)
s = p.slides[0]
# LibreOffice recomputes autofit per render, which shifts titles by ~2px between build states.
# Removing autofit is pixel-identical for the full slide (verified) and keeps builds stable.
# Where PowerPoint stored a shrink (fontScale / lnSpcReduction), bake it into the sizes so the look is kept.
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
ns = {'a': A}
for sh in s.shapes:
    if not sh.has_text_frame: continue
    body = sh.text_frame._txBody
    bp = body.find('a:bodyPr', ns)
    for el in list(bp):
        if el.tag.endswith('normAutofit'):
            fs = int(el.get('fontScale', '100000')) / 100000
            red = int(el.get('lnSpcReduction', '0')) / 100000
            # Only titles keep their stored shrink; on slide 3 one card heading was shrunk to 77.5%
            # while its three siblings wrap to two lines at full size, so it is rendered at full size to match.
            if not sh.is_placeholder: fs, red = 1, 0
            if fs != 1:
                for tag in ('a:rPr', 'a:endParaRPr', 'a:defRPr'):
                    for r in body.iter('{%s}%s' % (A, tag.split(':')[1])):
                        if r.get('sz'): r.set('sz', str(int(round(int(r.get('sz')) * fs))))
                for sp in body.iter('{%s}spcPts' % A):
                    sp.set('val', str(int(round(int(sp.get('val')) * fs))))
            if red:
                for sp in body.iter('{%s}spcPct' % A):
                    sp.set('val', str(int(round(int(sp.get('val')) * (1 - red)))))
        if el.tag.endswith('Autofit') or el.tag.endswith('spAutoFit'): bp.remove(el)
if show != "all":
    keep = set(show)
    for j, sh in reversed(list(enumerate(s.shapes))):
        if j not in keep: sh._element.getparent().remove(sh._element)
p.save(dst)
'''
open(f"{D}/build/_render.py", "w").write(RENDER)

def frame_for(step):
    key = hashlib.md5(json.dumps([step["slide"], step["show"]]).encode()).hexdigest()[:10]
    png = f"{fr_dir}/s{step['slide']}_{key}.png"
    if os.path.exists(png): return png
    tmp = f"{D}/build/tmp_{key}"; os.makedirs(tmp, exist_ok=True)
    subprocess.run(["/usr/local/bin/python3", f"{D}/build/_render.py", f"{D}/deck.pptx", f"{tmp}/f.pptx",
                    str(step["slide"]), json.dumps(step["show"])], check=True)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, f"{tmp}/f.pptx"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-scale-to-x", str(W), "-scale-to-y", str(H),
                    f"{tmp}/f.pdf", png[:-4]], check=True)
    shutil.rmtree(tmp)
    return png

frames = [frame_for(s) for s in script]
print("frames:", len(set(frames)), "unique")

# ---------- 2. narration ----------
from kokoro_onnx import Kokoro
k = Kokoro(f"{D}/tts/kokoro-v1.0.onnx", f"{D}/tts/voices-v1.0.bin")
lang = "en-gb" if VOICE[0] == "b" else "en-us"

def trim(a, thr=0.004, pad=0.06):
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx): return a
    s, e = max(0, idx[0] - int(pad * SR)), min(len(a), idx[-1] + int(pad * SR))
    return a[s:e]

clips = []
for i, s in enumerate(script):
    f = f"{au_dir}/{i:02d}_{hashlib.md5(s['tts'].encode()).hexdigest()[:8]}.wav"
    if not os.path.exists(f):
        a, sr = k.create(s["tts"], voice=VOICE, speed=SPEED, lang=lang)
        assert sr == SR
        sf.write(f, trim(a.astype(np.float32)), SR)
    a, _ = sf.read(f, dtype="float32")
    clips.append(a)

# ---------- 3. timeline: step i is on screen for lead + speech + pause ----------
starts, durs, track = [], [], [np.zeros(int(LEAD_IN * SR), np.float32)]
t = LEAD_IN
for i, (s, a) in enumerate(zip(script, clips)):
    starts.append(t)
    track.append(a); track.append(np.zeros(int(s["pause"] * SR), np.float32))
    t += len(a) / SR + s["pause"]
audio = np.concatenate(track)
# normalise to about -16 LUFS-ish peak headroom; loudnorm applied in ffmpeg anyway
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write(f"{D}/build/narration.wav", audio, SR)
total = len(audio) / SR
# visual segment boundaries: step i visible from (start_i) to (start_{i+1}); first one from 0
trans = []
for i in range(len(script) - 1):
    trans.append(T_SLIDE if script[i + 1]["slide"] != script[i]["slide"] else T_BUILD)
# each crossfade runs inside the silence before the next sentence, finishing as the voice starts
bounds = [0.0] + [starts[k] - trans[k - 1] for k in range(1, len(script))] + [total]
seg = [bounds[i + 1] - bounds[i] for i in range(len(script))]

# ---------- 4. video: still images chained with xfade; each clip extended by its outgoing transition ----------
inputs, filt = [], []
for i, f in enumerate(frames):
    L = seg[i] + (trans[i] if i < len(trans) else 0)
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{L:.3f}", "-i", f]
    filt.append(f"[{i}:v]format=yuv420p,setsar=1[v{i}]")
prev, off = "v0", 0.0
for i, T in enumerate(trans):
    off += seg[i]
    kind = "fade"
    filt.append(f"[{prev}][v{i+1}]xfade=transition={kind}:duration={T}:offset={off - 0 :.3f}[x{i}]")
    prev = f"x{i}"
filt.append(f"[{prev}]fade=t=in:st=0:d=0.6,fade=t=out:st={total-0.8:.3f}:d=0.8[vout]")
na = len(frames)
filt.append(f"[{na}:a]loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=out:st={total-0.8:.3f}:d=0.8,aresample=48000[aout]")

# ---------- 5. captions ----------
def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"

def split_caption(text, start, dur, maxlen=90):
    # split long captions on sentence / clause boundaries, timed by character share
    import re
    parts = re.split(r"(?<=[.?!])\s+", text)
    chunks = []
    for p in parts:
        while len(p) > maxlen:
            cut = max(p.rfind(", ", 0, maxlen), p.rfind(": ", 0, maxlen))
            if cut < 20: cut = p.rfind(" ", 0, maxlen)
            chunks.append(p[:cut + 1].strip()); p = p[cut + 1:].strip()
        if p: chunks.append(p)
    # merge tiny chunks
    merged = []
    for c in chunks:
        if merged and len(merged[-1]) + len(c) + 1 <= maxlen: merged[-1] += " " + c
        else: merged.append(c)
    n = sum(len(c) for c in merged); out = []; t0 = start
    for c in merged:
        d = dur * len(c) / n; out.append((t0, t0 + d, c)); t0 += d
    return out

srt, n = [], 1
for i, (s, a) in enumerate(zip(script, clips)):
    for (a0, a1, c) in split_caption(s["caption"], starts[i], len(a) / SR):
        srt.append(f"{n}\n{ts(a0)} --> {ts(a1)}\n{c}\n"); n += 1
open(f"{out_dir}/{OUT}.srt", "w").write("\n".join(srt))

cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", f"{D}/build/narration.wav",
       "-i", f"{out_dir}/{OUT}.srt",
       "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]", "-map", f"{na+1}:s",
       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "stillimage", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
       "-movflags", "+faststart", "-t", f"{total:.3f}", f"{out_dir}/{OUT}.mp4"]
subprocess.run(cmd, check=True)
json.dump({"voice": VOICE, "speed": SPEED, "total": total, "starts": starts, "seg": seg, "frames": frames},
          open(f"{out_dir}/{OUT}.timeline.json", "w"), indent=1)
print(f"done: {out_dir}/{OUT}.mp4  {total:.1f}s")
