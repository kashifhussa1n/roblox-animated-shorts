"""Final audio + captions: voice + synthesized SFX + music bed at a fixed RMS level, and an .ass file with one-word pop
captions (per-speaker colours) and top day/time labels.

project.json:
  "music":    {"file": "audio/song.mp3", "db": -25, "fade_out": 2.0}       (file "" = no music)
  "sfx":      [{"kind": "honk", "beat": 1, "word": "honk", "offset": 0.0, "gain": 1.0}, ...]
              kinds: honk whoosh splat knock slam pop chime chime_down blips splash clink water
              time = start of the word in that beat (+offset s); "frac": 0.5 instead of "word" = that point of the beat;
              "dur" for blips/water. Knocks the film reported (film.knock_event) are added automatically.
  "labels":   [{"beat": 1, "from": 0, "to": 1, "text": "MONDAY"}]          (top-of-screen day/time cards)
  "captions": {"font": "", "size": 118, "y": 1400, "label_y": 250, "numbers": true}
Usage: python pipeline/mix.py <project_dir> [--nomusic]
Writes out/mix.wav (or out/mix_nomusic.wav) and out/captions.ass"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_project, beats, title_font, font_family

proj = sys.argv[1]; NOMUSIC = '--nomusic' in sys.argv
cfg = load_project(proj); B = beats(proj); SR = 48000
VD = os.path.join(proj, 'voice'); OUTD = os.path.join(proj, 'out'); os.makedirs(OUTD, exist_ok=True)
T = json.load(open(os.path.join(VD, 'timing.json'))); W = json.load(open(os.path.join(VD, 'words.json')))
evp = os.path.join(VD, 'film_events.json'); EV = json.load(open(evp)) if os.path.exists(evp) else {'knocks': [], 'shots': []}
vp = os.path.join(VD, 'voice_final.wav')
if os.path.exists(vp):
    voice, vsr = sf.read(vp, dtype='float32'); voice = voice.mean(1) if voice.ndim > 1 else voice
    voice = np.interp(np.arange(int(len(voice) * SR / vsr)) / SR, np.arange(len(voice)) / vsr, voice).astype(np.float32)
else:
    print('no voice_final.wav: mixing SFX + music only'); voice = np.zeros(1, np.float32)
DUR = T[-1][1] + 0.6; N = int(DUR * SR); rng = np.random.default_rng(11)
fsec = lambda fr: (fr - 1) / 30.0


def put(buf, x, at, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if 0 <= i < len(buf): buf[i:j] += (np.asarray(x)[:j - i] * g).astype(np.float32)


bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'bp', fs=SR, output='sos'), x)
lp = lambda x, f: sosfilt(butter(2, f, 'lp', fs=SR, output='sos'), x)
tt = lambda d: np.arange(int(d * SR)) / SR


def honk(d=0.55):
    t = tt(d); s = np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 523 * t)) * 0.5
    return lp(s, 2400) * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.05) * 0.35
def whoosh(d=0.4, a=0.22):
    t = tt(d); return bp(rng.standard_normal(len(t)), 500, 4500) * np.sin(np.pi * t / d) ** 2 * a
def splat():
    t = tt(0.45); return np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.05) * 0.6 + bp(rng.standard_normal(len(t)), 300, 3000) * np.exp(-t / 0.08) * 0.5
def knock():
    t = tt(0.16); return (np.sin(2 * np.pi * 190 * t) * 0.7 + bp(rng.standard_normal(len(t)), 800, 3000) * 0.4) * np.exp(-t / 0.025) * 0.7
def slam():
    t = tt(0.7); return (np.sin(2 * np.pi * 62 * t) + bp(rng.standard_normal(len(t)), 120, 2500) * 0.7) * np.exp(-t / 0.09) * 0.8
def pop():
    t = tt(0.22); f = 900 * np.exp(-t * 9) + 180; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * 0.4
def bell(f, d=0.8, a=0.1):
    t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * 5) * a
def splash():
    t = tt(1.1); nz = rng.standard_normal(len(t))
    body = bp(nz, 250, 6000) * (np.exp(-t / 0.06) * 1.2 + np.exp(-t / 0.35) * 0.35)
    drops = np.zeros(len(t))
    for _ in range(40):
        i = int(rng.uniform(0.05, 0.9) * SR); f = rng.uniform(600, 2400); d = tt(0.04)
        drops[i:i + len(d)] += np.sin(2 * np.pi * f * (1 + 2 * d) * d)[:len(drops) - i] * np.exp(-d / 0.012)[:len(drops) - i] * 0.2
    return (body + drops * np.exp(-t / 0.5)) * 0.6
def water(d):
    t = tt(d); x = lp(bp(rng.standard_normal(len(t)), 300, 5000), 3000) * 0.25
    f = int(0.15 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); return x
def clink():
    t = tt(0.12); f = rng.uniform(1800, 4200); return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.6 * t)) * np.exp(-t / 0.02) * 0.3


def word_time(b, tok, k=0):
    c = [w for w in W if w['line'] == b and tok.lower() in w['w'].lower()]
    return c[min(k, len(c) - 1)]['s'] if c else (T[b][0] + T[b][1]) / 2


sfx = np.zeros(N, np.float32)
for c in cfg.get('sfx', []):
    b = c['beat']
    at = (word_time(b, c['word'], c.get('k', 0)) if 'word' in c else T[b][0] + (T[b][1] - T[b][0]) * c.get('frac', 0.0)) + c.get('offset', 0.0)
    g = c.get('gain', 1.0); kind = c['kind']
    if kind == 'chime' or kind == 'chime_down':
        for k, m in enumerate((76, 79, 83, 88) if kind == 'chime' else (88, 83, 79, 76)):
            put(sfx, bell(440 * 2 ** ((m - 69) / 12)), at + k * 0.07, g)
    elif kind == 'blips':
        t = at
        while t < at + c.get('dur', 2.0):
            u = tt(0.06); put(sfx, np.sign(np.sin(2 * np.pi * rng.choice([660, 880, 990, 1320]) * u)) * np.exp(-u * 30) * 0.05, t, g); t += rng.uniform(0.12, 0.3)
    elif kind == 'water':
        put(sfx, water(c.get('dur', 2.0)), at, g)
    else:
        put(sfx, dict(honk=honk, whoosh=whoosh, splat=splat, knock=knock, slam=slam, pop=pop, splash=splash, clink=clink)[kind](), at, g)
for fr in EV.get('knocks', []):
    put(sfx, knock(), fsec(fr))

rms = lambda x: float(np.sqrt(np.mean(x ** 2) + 1e-12))
vbuf = np.zeros(N, np.float32); vbuf[:min(N, len(voice))] = voice[:N]
if np.any(vbuf):
    vbuf *= 0.2 / rms(vbuf[vbuf != 0])
vpk = float(np.abs(vbuf).max()) or 0.5; spk = float(np.abs(sfx).max())
if spk > 0.7 * vpk: sfx *= 0.7 * vpk / spk
bus = vbuf + sfx
mc = cfg.get('music', {}); mf = mc.get('file', '')
music = np.zeros(N, np.float32)
if mf and not NOMUSIC:
    import subprocess
    mpath = mf if os.path.isabs(mf) else os.path.join(proj, mf)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mpath, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    mus = np.frombuffer(raw, np.float32).copy()
    music[:min(N, len(mus))] = mus[:N]
    fo = int(mc.get('fade_out', 2.0) * SR); music[-fo:] *= np.linspace(1, 0, fo); music[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))
    music *= (10 ** (mc.get('db', -25) / 20)) / rms(music[music != 0])          # steady bed at the requested RMS level
lo, hi = 0.0, 1.0                                    # largest voice/SFX gain that keeps the peak <= 0.95 without touching the music
for _ in range(30):
    k = (lo + hi) / 2
    lo, hi = (k, hi) if np.abs(bus * k + music).max() <= 0.95 else (lo, k)
mix = bus * lo + music
out = os.path.join(OUTD, 'mix_nomusic.wav' if (NOMUSIC or not mf) else 'mix.wav')
sf.write(out, np.stack([mix, mix], 1), SR)
print(f'{out}  {DUR:.2f} s  voice/SFX gain {20 * np.log10(max(lo, 1e-6)):.1f} dB  peak {np.abs(mix).max():.2f}' + (f'  music RMS {mc.get("db", -25)} dB' if mf and not NOMUSIC else ''))

# ---- captions
cc = cfg['captions']; fpath, _ = title_font()
fam = cc.get('font') or (font_family(fpath) if fpath else 'Arial')
def ts(x):
    return f'{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}'
def bgr(h):
    h = h.lstrip('#'); return f'&H{h[4:6]}{h[2:4]}{h[0:2]}&'.upper()
NUM = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
       'twelve': '12', 'fifty': '50', 'hundred': '100', 'twenty-four': '24'} if cc.get('numbers', True) else {}
caps = []; i = 0
while i < len(W):
    w = W[i]; word = ''.join(ch for ch in w['w'] if ch.isalnum() or ch in "'-").lower().strip('-'); s, e = w['s'], w['e']
    if word in NUM:
        word = NUM[word]
        if i + 1 < len(W) and W[i + 1]['w'].lower().strip('.,!?') in ('pm', 'am'):
            word += W[i + 1]['w'].lower().strip('.,!?'); e = W[i + 1]['e']; i += 1
    caps.append(dict(w=word, s=s, e=e, who=B[w['line']]['who'])); i += 1
lines = ['[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', '', '[V4+ Styles]',
         'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
         f"Style: W,{fam},{cc.get('size', 118)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H8C000000,1,0,0,0,100,100,1,0,1,9,5,5,40,40,0,1",
         f"Style: D,{fam},{int(cc.get('size', 118) * 0.65)},&H0000D7FF,&H00FFFFFF,&H00000000,&H8C000000,1,0,0,0,100,100,2,0,1,7,4,5,40,40,0,1",
         '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
for k, c in enumerate(caps):
    s = c['s']; e = max(caps[k + 1]['s'] if k + 1 < len(caps) else c['e'] + 0.4, s + 0.12)
    col = cfg['speakers'].get(c['who'], {}).get('caption_color', '#FFFFFF')
    tint = '' if col.upper() == '#FFFFFF' else f'\\c{bgr(col)}'
    lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},W,,0,0,0,,{{\\pos(540,{cc.get('y', 1400)}){tint}\\fscx70\\fscy70\\t(0,80,\\fscx108\\fscy108)\\t(80,140,\\fscx100\\fscy100)}}{c['w']}")
for lab in cfg.get('labels', []):
    b = lab['beat']; s = T[b][0] + (T[b][1] - T[b][0]) * lab.get('from', 0); e = T[b][0] + (T[b][1] - T[b][0]) * lab.get('to', 1) - 0.05
    lines.append(f"Dialogue: 1,{ts(s)},{ts(e)},D,,0,0,0,,{{\\pos(540,{cc.get('label_y', 250)})\\fad(120,120)\\fscx80\\fscy80\\t(0,120,\\fscx100\\fscy100)}}{lab['text']}")
open(os.path.join(OUTD, 'captions.ass'), 'w', encoding='utf-8').write('\n'.join(lines))
print(f'captions.ass  {len(caps)} words, {len(cfg.get("labels", []))} labels, font "{fam}"')
