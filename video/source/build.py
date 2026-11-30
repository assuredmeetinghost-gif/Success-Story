"""Build a narrated video from deck.pptx + script.json.

Usage: python build.py [voice] [speed] [outname]
Run with the TTS venv python (has kokoro_onnx, soundfile, numpy). python-pptx is imported from system python via subprocess.
"""
import json, os, re, subprocess, sys, hashlib, shutil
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
def trim(a, thr=0.004, pad=0.06):
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx): return a
    s, e = max(0, idx[0] - int(pad * SR)), min(len(a), idx[-1] + int(pad * SR))
    return a[s:e]

clips = []
if VOICE == "clone":
    # takes chosen by vc/genall.py (presenter's cloned voice); one file per step, 24 kHz mono
    sel = json.load(open(f"{D}/vc/takes/selected.json"))
    assert len(sel) == len(script), "selected takes do not match script steps"
    for i, f in enumerate(sel):
        a, sr = sf.read(f"{D}/vc/{f}", dtype="float32"); assert sr == SR
        # equal-loudness per sentence so takes from different runs sit at one level
        a = trim(a, thr=0.002, pad=0.12)
        a = a / max(1e-6, np.sqrt((a ** 2).mean())) * 0.08
        fi, fo = int(0.008 * SR), int(0.030 * SR)          # raised-cosine fades: no clicks at joins
        a[:fi] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))
        a[-fo:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))
        clips.append(a)
else:
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{D}/tts/kokoro-v1.0.onnx", f"{D}/tts/voices-v1.0.bin")
    lang = "en-gb" if VOICE[0] == "b" else "en-us"
for i, s in enumerate(script if VOICE != "clone" else []):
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
_m = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{D}/build/narration.wav", "-af",
                     "highpass=f=60,ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
_I = float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", _m)[-1])
LN = f"volume={-16.0 - _I:.2f}dB,alimiter=limit=0.84:attack=1:release=60:level=disabled"
print(f"narration integrated {_I:.1f} LUFS -> gain {-16.0 - _I:+.2f} dB")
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
filt.append(f"[{prev}]fade=t=in:st=0:d=0.6,fade=t=out:st={total-0.8:.3f}:d=0.8,format=yuv420p[vout]")
na = len(frames)
filt.append(f"[{na}:a]highpass=f=60,{LN},afade=t=out:st={total-0.8:.3f}:d=0.8,aresample=48000[aout]")

# ---------- 5. captions ----------
def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"

def split_caption_old(text, start, dur, maxlen=90):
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

import re, textwrap
def chunks_of(text, maxlen=84):
    out = []
    for p in re.split(r"(?<=[.?!:])\s+", text):
        while len(p) > maxlen:
            cut = max(p.rfind(", ", 0, maxlen), p.rfind("; ", 0, maxlen))
            if cut < 25: cut = p.rfind(" ", 0, maxlen)
            out.append(p[:cut + 1].strip()); p = p[cut + 1:].strip()
        if p: out.append(p)
    merged = []
    for c in out:
        if merged and len(textwrap.wrap(merged[-1] + " " + c, 42)) <= 2: merged[-1] += " " + c
        else: merged.append(c)
    final = []
    for c in merged:                      # hard rule: every cue fits on two 42-char lines
        stack = [c]
        while stack:
            x = stack.pop(0)
            if len(textwrap.wrap(x, 42)) <= 2: final.append(x); continue
            mid = len(x) // 2
            cands = [m.start() + 1 for m in re.finditer(r"[,;:] ", x)] or [m.start() for m in re.finditer(" ", x)]
            cut = min(cands, key=lambda k: abs(k - mid))
            stack[:0] = [x[:cut].strip(), x[cut:].strip()]
    return final
def pauses(a):
    hop = int(0.01 * SR); fr = a[:len(a) // hop * hop].reshape(-1, hop)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9); thr = np.percentile(db, 90) - 30
    q = db < thr; res = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if j - i >= 8: res.append((i + j) / 2 * hop / SR)   # >= 80 ms dip: centre time
            i = j
        else: i += 1
    return res
def split_caption(text, start, a):
    dur = len(a) / SR; cs = chunks_of(text)
    if len(cs) == 1: return [(start, start + dur, cs[0])]
    n = sum(len(c) for c in cs); P = pauses(a); b = [0.0]; acc = 0
    for c in cs[:-1]:
        acc += len(c); guess = dur * acc / n
        near = [p for p in P if abs(p - guess) <= 1.3 and p > b[-1] + 0.6 and p < dur - 0.6]
        b.append(min(near, key=lambda p: abs(p - guess)) if near else guess)
    b.append(dur)
    return [(start + b[k], start + b[k + 1], cs[k]) for k in range(len(cs))]
def two_lines(c):
    if len(c) <= 42: return c
    # balanced break: both lines <= 42 chars, as equal as possible
    sp = [m.start() for m in re.finditer(" ", c) if m.start() <= 42 and len(c) - m.start() - 1 <= 42]
    if not sp: return "\n".join(textwrap.wrap(c, 42))
    k = min(sp, key=lambda k: abs(k - len(c) / 2))
    return c[:k] + "\n" + c[k + 1:]
srt, n = [], 1
for i, (s, a) in enumerate(zip(script, clips)):
    cues = split_caption(s["caption"], starts[i], a)
    nxt = starts[i + 1] - 0.05 if i + 1 < len(starts) else total - 0.3
    cues[-1] = (cues[-1][0], max(cues[-1][1], nxt), cues[-1][2])
    for (a0, a1, c) in cues:
        c = two_lines(c)
        srt.append(f"{n}\n{ts(a0)} --> {ts(a1)}\n{c}\n"); n += 1
open(f"{out_dir}/{OUT}.srt", "w").write("\n".join(srt))

cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", f"{D}/build/narration.wav",
       "-i", f"{out_dir}/{OUT}.srt",
       "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]", "-map", f"{na+1}:s",
       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "stillimage", "-r", str(FPS),
       "-pix_fmt", "yuv420p", "-profile:v", "high", "-level:v", "4.1", "-ac", "2",
       "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
       "-movflags", "+faststart", "-t", f"{total:.3f}", f"{out_dir}/{OUT}.mp4"]
subprocess.run(cmd, check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out_dir}/{OUT}.mp4", "-map", "0:a", "-c", "copy", f"{out_dir}/{OUT}.m4a"], check=True)
json.dump({"voice": VOICE, "speed": SPEED, "total": total, "starts": starts, "seg": seg, "frames": frames},
          open(f"{out_dir}/{OUT}.timeline.json", "w"), indent=1)
print(f"done: {out_dir}/{OUT}.mp4  {total:.1f}s")
