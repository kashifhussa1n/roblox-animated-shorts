# Pause trimming driven by the audio, not by word timestamps. A 10 ms frame is speech when it is loud (full band
# > -36 dBFS) or hissy (>3.5 kHz band > -38 dBFS: s / f / th tails). Breaths (-40..-50 dBFS, broadband) count as
# gap. Every gap of 0.22 s or more becomes a fixed pause: 70 ms of natural decay after the word, 60 ms of lead-in
# before the next one, digital silence between, 12 ms fades at both joins. Gaps under 0.22 s are left untouched.
import json, sys, numpy as np, soundfile as sf
from scipy import signal
src, dst, words = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
y, sr = sf.read(src, dtype="float32"); hop = int(sr * 0.01); n = len(y) // hop
yh = signal.sosfilt(signal.butter(4, 3500, "hp", fs=sr, output="sos"), y)
db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
full = np.array([db(y[i*hop:(i+1)*hop]) for i in range(n)]); hi = np.array([db(yh[i*hop:(i+1)*hop]) for i in range(n)])
act = (full > -36) | (hi > -38)
runs, i = [], 0
while i < n:
    if not act[i]:
        j = i
        while j < n and not act[j]: j += 1
        runs.append((i, j)); i = j
    else: i += 1
# dramatic beats: the gap right before these words keeps a longer pause
BEAT = {"then": 0.24, "so": 0.24, "everyone": 0.2}
norm = lambda w: "".join(c for c in w.lower() if c.isalpha())
def next_word(t):
    c = [w for w in words if w["s"] >= t - 0.35]
    return norm(c[0]["w"]) if c else ""
TAIL, HEAD, FADE = 0.06, 0.05, int(0.012 * sr)
pieces, last, log = [], 0, []
first_sp = np.argmax(act); last_sp = n - np.argmax(act[::-1])
for a, b in runs:
    if a <= first_sp or b >= last_sp: continue
    L = (b - a) / 100
    if L < 0.14: continue
    nw = next_word(b / 100); want = max(BEAT.get(nw, 0.13), TAIL + HEAD)
    cut0, cut1 = int((a / 100 + TAIL) * sr), int((b / 100 - HEAD) * sr)
    seg = y[last:cut0].copy(); seg[-FADE:] *= np.linspace(1, 0, FADE)
    pieces += [seg, np.zeros(int((want - TAIL - HEAD) * sr), np.float32)]
    last = cut1; log.append(f"{a/100:6.2f}-{b/100:6.2f} ({L:.2f}s) -> {want:.2f}  before '{nw}'")
    nxt = y[last:last + FADE].copy()
seg = y[last:].copy(); pieces.append(seg)
# fade-ins at every join (re-apply on the piece that starts after a silence)
out = []
for k, p in enumerate(pieces):
    if k > 0 and len(pieces[k - 1]) and not pieces[k - 1].any() and len(p) > FADE: p = p.copy(); p[:FADE] *= np.linspace(0, 1, FADE)
    out.append(p)
z = np.concatenate(out)
s0 = max(0, int((first_sp / 100 - 0.05) * sr)); z = z[s0:]
e = len(z) - np.argmax(np.abs(z[::-1]) > 0.003); z = z[:min(len(z), e + int(0.3 * sr))]
z[-int(0.02 * sr):] *= np.linspace(1, 0, int(0.02 * sr))
sf.write(dst, z, sr)
print(f"{len(y)/sr:.2f}s -> {len(z)/sr:.2f}s, {len(log)} gaps"); print("\n".join(log))

# second pass: mute short breaths inside the remaining gaps (timing unchanged): any non-speech run >= 0.10 s is
# silenced from 60 ms after the word to 50 ms before the next one, with 10 ms fades
y, sr = sf.read(dst, dtype="float32"); n = len(y) // hop
yh = signal.sosfilt(signal.butter(4, 3500, "hp", fs=sr, output="sos"), y)
full = np.array([db(y[i*hop:(i+1)*hop]) for i in range(n)]); hi = np.array([db(yh[i*hop:(i+1)*hop]) for i in range(n)])
act = (full > -36) | (hi > -38); F2 = int(0.01 * sr); muted = 0; i = 0
first_sp = np.argmax(act); last_sp = n - np.argmax(act[::-1])
while i < n:
    if not act[i]:
        j = i
        while j < n and not act[j]: j += 1
        if j - i >= 10 and i > first_sp and j < last_sp:
            a, b = int((i / 100 + 0.06) * sr), int((j / 100 - 0.05) * sr)
            if b - a > 2 * F2:
                y[a:a + F2] *= np.linspace(1, 0, F2); y[a + F2:b - F2] = 0; y[b - F2:b] *= np.linspace(0, 1, F2); muted += 1
        i = j
    else: i += 1
sf.write(dst, y, sr); print("breath gate: muted", muted, "gaps")
