"""Synthesize a quiet ambient pad bed matched to tl.json (stereo, 48 kHz) -> music.wav"""
import json, os, numpy as np, soundfile as sf
D = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(f"{D}/tl.json")); SR = 48000; total = tl["total"]; N = int(total * SR)
t = np.arange(N) / SR
NOTE = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
def hz(n, octv): return 440.0 * 2 ** ((NOTE[n] + 12 * (octv - 4) - 9) / 12)
MINOR = [("D", ["D", "F", "A"]), ("Bb", ["Bb", "D", "F"]), ("F", ["F", "A", "C"]), ("C", ["C", "E", "G"])]
MAJOR = [("F", ["F", "A", "C"]), ("C", ["C", "E", "G"]), ("Bb", ["Bb", "D", "F"]), ("F", ["F", "A", "C"])]
sc = {s["name"]: s for s in tl["scenes"]}
bright_from = sc["solution"]["in"]
CH = 7.0                                  # seconds per chord
L = np.zeros(N); R = np.zeros(N)
k = 0; start = 0.0
rng = np.random.default_rng(7)
while start < total:
    prog = MAJOR if start >= bright_from - 1 else MINOR
    root, tri = prog[k % 4]
    s0, s1 = int(max(0, start - 1.5) * SR), int(min(total, start + CH + 1.5) * SR)
    seg = np.arange(s0, s1) / SR - start
    env = np.clip((seg + 1.5) / 3.0, 0, 1) * np.clip((CH + 1.5 - seg) / 3.0, 0, 1)   # 3 s crossfades
    env = 0.5 - 0.5 * np.cos(np.pi * env)
    for j, n in enumerate(tri):
        for side, det in ((L, 0.9985), (R, 1.0015)):
            f = hz(n, 3 if j == 0 else 4) * det
            ph = rng.uniform(0, 2 * np.pi)
            w = np.sin(2 * np.pi * f * (seg + start) + ph) + .28 * np.sin(4 * np.pi * f * (seg + start) + ph) + .08 * np.sin(6 * np.pi * f * (seg + start))
            side[s0:s1] += .16 * env * w
    for side in (L, R):                      # soft bass root
        side[s0:s1] += .22 * env * np.sin(2 * np.pi * hz(root, 2) * (seg + start))
    start += CH; k += 1
# gentle low-pass (one-pole, ~2.2 kHz) and slow tremolo for movement
a = np.exp(-2 * np.pi * 2200 / SR)
for side in (L, R):
    y = 0.0
    out = np.empty_like(side)
    # vectorised one-pole via lfilter equivalent
    from scipy.signal import lfilter
    side[:] = lfilter([1 - a], [1, -a], side)
mod = 1 + .06 * np.sin(2 * np.pi * t / 9.0)
L *= mod; R *= mod[::-1] if False else mod
# section swells at scene transitions, and fade in/out
gain = np.ones(N)
for s in tl["scenes"][1:]:
    c = s["in"] + .45
    gain += .45 * np.exp(-((t - c) / 1.1) ** 2)
gain *= np.clip(t / 3.0, 0, 1) * np.clip((total - t) / 4.0, 0, 1)
L *= gain; R *= gain
# soft low accents on key reveals
for name in ("problem.s1", "problem.s2", "problem.s3", "imp.total"):      # accents land in the pause after the number
    bi = tl["beat_of"].get(name)
    if bi is None: continue
    t0 = tl["starts"][bi] + tl["durs"][bi] + .12; i0 = int(t0 * SR); n = int(1.6 * SR)
    tt = np.arange(n) / SR; hit = np.sin(2 * np.pi * (55 - 12 * tt) * tt) * np.exp(-tt * 3.2) * .55
    for side in (L, R): side[i0:i0 + n] += hit[: max(0, min(n, N - i0))]
m = np.stack([L, R], 1); m /= np.abs(m).max(); m *= .7
sf.write(f"{D}/music.wav", m.astype(np.float32), SR)
print(f"music.wav {total:.1f}s")
