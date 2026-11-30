"""tl.json + voice.wav + music.wav + index.html -> out/<name>.mp4 (with music) and out/<name>_voice_only.mp4, .m4a, .srt
usage: python assemble.py NAME [--skip-video]"""
import json, os, re, sys, subprocess, textwrap, numpy as np, soundfile as sf
D = os.path.dirname(os.path.abspath(__file__)); NAME = sys.argv[1]; OUT = f"{D}/out"; os.makedirs(OUT, exist_ok=True)
tl = json.load(open(f"{D}/tl.json")); beats = json.load(open(f"{D}/story.json"))["beats"]
FPS = 30; total = tl["total"]; NF = int(round(total * FPS))
def run(cmd, **k): return subprocess.run(cmd, check=True, **k)

# ---------- 1. video: 3 parallel renderers -> concat ----------
vid = f"{OUT}/{NAME}_video.mp4"
if "--skip-video" not in sys.argv:
    W = 3; cuts = [round(NF * i / W) for i in range(W + 1)]
    procs = [subprocess.Popen(["node", f"{D}/render.js", f"{D}/tl.json", f"{OUT}/_part{i}.mp4", str(cuts[i]), str(cuts[i + 1]), str(FPS)]) for i in range(W)]
    for p in procs: assert p.wait() == 0
    open(f"{OUT}/_parts.txt", "w").write("".join(f"file '_part{i}.mp4'\n" for i in range(W)))
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/_parts.txt", "-c", "copy", vid])

# ---------- 2. audio ----------
def lufs(path, af=""):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", (af + "," if af else "") + "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", e)[-1])
VI = lufs(f"{D}/voice.wav"); MI = lufs(f"{D}/music.wav")
mgain = (VI - 15.5) - MI                     # bed ~15.5 LU under the voice; gentle ~6 dB duck under speech
mix = f"{OUT}/_mix.wav"
run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{D}/voice.wav", "-i", f"{D}/music.wav", "-filter_complex",
     "[0:a]aresample=48000,highpass=f=70,pan=stereo|c0=c0|c1=c0,asplit=2[v][sc];"
     f"[1:a]volume={mgain:.2f}dB[m];[m][sc]sidechaincompress=threshold=0.05:ratio=2.5:attack=180:release=2000:knee=6[md];"
     "[v][md]amix=inputs=2:normalize=0:duration=longest[o]", "-map", "[o]", "-t", f"{total:.3f}", mix])
run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{D}/voice.wav", "-af", "aresample=48000,highpass=f=70,pan=stereo|c0=c0|c1=c0", f"{OUT}/_voice.wav"])
def master(src, dst):
    I = lufs(src); g = -16.0 - I
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", f"volume={g:.2f}dB,alimiter=limit=0.84:attack=1:release=60:level=disabled",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", dst])
master(mix, f"{OUT}/{NAME}.m4a"); master(f"{OUT}/_voice.wav", f"{OUT}/{NAME}_voice_only.m4a")

# ---------- 3. captions (split at real pauses, <= 2 lines x 42 chars) ----------
vo, SR = sf.read(f"{D}/voice.wav", dtype="float32")
def chunks_of(text):
    out = []
    for p in re.split(r"(?<=[.?!:])\s+", text):
        while len(textwrap.wrap(p, 42)) > 2:
            mid = len(p) // 2; c = [m.start() + 1 for m in re.finditer(r"[,;:] ", p)] or [m.start() for m in re.finditer(" ", p)]
            k = min(c, key=lambda x: abs(x - mid)); out.append(p[:k].strip()); p = p[k:].strip()
        if p: out.append(p)
    merged = []
    for c in out:
        if merged and len(textwrap.wrap(merged[-1] + " " + c, 42)) <= 2: merged[-1] += " " + c
        else: merged.append(c)
    return merged
def pauses(a):
    hop = int(.01 * SR); fr = a[:len(a) // hop * hop].reshape(-1, hop); db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    q = db < np.percentile(db, 90) - 30; res = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if j - i >= 12: res.append(((i + j) / 2 * hop / SR, (j - i) * hop / SR))
            i = j
        else: i += 1
    return res
def two_lines(c):
    if len(c) <= 42: return c
    sp = [m.start() for m in re.finditer(" ", c) if m.start() <= 42 and len(c) - m.start() - 1 <= 42]
    sp = [k for k in sp if not (re.search(r"\d[\d.,%]*$", c[:k]) and re.match(r"(percent|points|million|stores|weeks|months|%)", c[k + 1:]))]
    if not sp: return "\n".join(textwrap.wrap(c, 42))
    punct = [k for k in sp if c[k - 1] in ".?!,:;" and min(k, len(c) - k) >= 12]
    k = min(punct or sp, key=lambda k: abs(k - len(c) / 2)); return c[:k] + "\n" + c[k + 1:]
def ts(x): h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
srt = []; n = 1
for i, b in enumerate(beats):
    st, du = tl["starts"][i], tl["durs"][i]; a = vo[int(st * SR):int((st + du) * SR)]
    cs = chunks_of(b.get("cap") or b["say"]); P = pauses(a); bd = [0.0]; tot = sum(len(c) for c in cs); acc = 0
    for c in cs[:-1]:
        acc += len(c); g = du * acc / tot; near = [p for p in P if abs(p[0] - g) <= 2.0 and p[0] > bd[-1] + .6 and p[0] < du - .6]
        bd.append(max(near, key=lambda p: p[1] - .25 * abs(p[0] - g))[0] if near else g)
    bd.append(du)
    nxt = (tl["starts"][i + 1] - .05) if i + 1 < len(beats) else total - .5
    for k, c in enumerate(cs):
        e = st + bd[k + 1] if k < len(cs) - 1 else max(st + du, min(nxt, st + du + 1.5))
        srt.append(f"{n}\n{ts(st + bd[k])} --> {ts(e)}\n{two_lines(c)}\n"); n += 1
open(f"{OUT}/{NAME}.srt", "w").write("\n".join(srt))

# ---------- 4. mux ----------
for audio, dst in ((f"{OUT}/{NAME}.m4a", f"{OUT}/{NAME}.mp4"), (f"{OUT}/{NAME}_voice_only.m4a", f"{OUT}/{NAME}_voice_only.mp4")):
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", audio, "-i", f"{OUT}/{NAME}.srt", "-map", "0:v", "-map", "1:a", "-map", "2:s",
         "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-movflags", "+faststart", "-t", f"{total:.3f}", dst])
print(f"done {NAME}: {total:.1f}s ({int(total // 60)}:{total % 60:04.1f}) | voice {VI:.1f} LUFS, music gain {mgain:+.1f} dB")
