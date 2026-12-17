"""Build the final voice track + word timings from TTS takes (any TTS: ElevenLabs, OpenAI, Kokoro, Piper, your mic...).

Inputs (project.json "voice"):
  narration : ONE audio file containing every narrator (N) beat in order (best prosody; generate it in one TTS call)
  clips     : {"<beat index>" | "<who>:<exact beat text>": "file"}  - one file per character line (any speaker != N);
              a narrator beat may also have its own clip, which then replaces that part of the narration.
Per speaker (project.json "speakers"): pitch (resample factor, e.g. 1.4 = kid narrator) and tempo (atempo, e.g. 0.9).

Steps: pitch/tempo -> trim long pauses (retrim.py) -> faster-whisper word times -> align to the exact script ->
splice character clips between narrator runs -> voice/voice_final.wav, voice/words.json, voice/timing.json.
Usage: python pipeline/voice.py <project_dir> [--gap 0.16] [--model small.en]"""
import difflib, json, os, subprocess, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_project, beats

proj = sys.argv[1]
GAP = float(sys.argv[sys.argv.index('--gap') + 1]) if '--gap' in sys.argv else 0.16
MODEL = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else 'small.en'
cfg = load_project(proj); B = beats(proj)
VD = os.path.join(proj, 'voice'); W = os.path.join(VD, 'work'); os.makedirs(W, exist_ok=True)
RETRIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'retrim.py')
SR = 44100
try:
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit('pip install faster-whisper   (needed for word timings)')
model = WhisperModel(MODEL, device='cpu', compute_type='int8')
norm = lambda w: ''.join(c for c in w.lower() if c.isalnum())
P = lambda p: p if os.path.isabs(p) else os.path.join(proj, p)


def spk(who):
    s = cfg['speakers'].get(who, {})
    return float(s.get('pitch', 1.0)), float(s.get('tempo', 1.0))


def process(src, dst, who):
    pitch, tempo = spk(who)
    tmp = dst + '.pt.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', f'asetrate={SR}*{pitch},aresample={SR},atempo={tempo}', '-ac', '1', '-ar', str(SR), tmp], check=True)
    pre = words_in(tmp); jp = dst + '.pre.json'; json.dump(pre, open(jp, 'w'))
    subprocess.run([sys.executable, RETRIM, tmp, dst, jp], check=True, capture_output=True)
    y, _ = sf.read(dst, dtype='float32')
    return (y.mean(1) if y.ndim > 1 else y), words_in(dst)


def words_in(path):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    segs, _ = model.transcribe(a, language='en', word_timestamps=True)
    return [dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3)) for s in segs for w in s.words]


def align(tokens, heard):
    """map script tokens to whisper times (interpolating the misses)"""
    t = [None] * len(tokens)
    sm = difflib.SequenceMatcher(a=[norm(x) for x in tokens], b=[norm(x['w']) for x in heard], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                t[i1 + k] = (heard[j1 + k]['s'], heard[j1 + k]['e'])
    known = [i for i, x in enumerate(t) if x]
    if not known:
        return [(i * 0.3, i * 0.3 + 0.25) for i in range(len(tokens))], 0
    for i in range(len(t)):
        if t[i] is None:
            p = max([k for k in known if k < i], default=None); n = min([k for k in known if k > i], default=None)
            if p is not None and n is not None:
                u = (i - p) / (n - p); s = t[p][1] + (t[n][0] - t[p][1]) * u; t[i] = (s, s + 0.15)
            else:
                t[i] = t[p] if p is not None else t[n]
    return t, len(known)


clips = cfg['voice'].get('clips', {})
def clip_for(i, b):
    return clips.get(str(i)) or clips.get(f"{b['who']}:{b['text']}")

narr = cfg['voice'].get('narration')
nar_beats = [i for i, b in enumerate(B) if b['who'] == 'N' and not clip_for(i, b)]
if nar_beats and not narr:
    sys.exit('project.json voice.narration is empty but narrator beats have no clips')
if nar_beats:
    ny, nw = process(P(narr), os.path.join(W, 'narration_t.wav'), 'N')
    ntok = [(i, tk) for i in nar_beats for tk in B[i]['text'].split()]
    ntimes, hit = align([tk for _, tk in ntok], nw)
    print(f'narration: matched {hit}/{len(ntok)} words')
out, cap = [], []
cur = 0.0; nstart = 0.0; i = 0
while i < len(B):
    b = B[i]
    if b['who'] == 'N' and not clip_for(i, b):
        run = []
        while i < len(B) and B[i]['who'] == 'N' and not clip_for(i, B[i]):
            run.append(i); i += 1
        idx = [k for k, (bi, _) in enumerate(ntok) if bi in run]
        last = idx[-1] == len(ntok) - 1
        src_end = len(ny) / SR if last else ntimes[idx[-1]][1] + 0.09
        seg = ny[int(nstart * SR):int(src_end * SR)].copy()
        f = int(0.01 * SR); seg[-f:] *= np.linspace(1, 0, f)
        for k in idx:
            cap.append(dict(w=ntok[k][1], s=round(cur + ntimes[k][0] - nstart, 3), e=round(cur + ntimes[k][1] - nstart, 3), line=ntok[k][0]))
        out.append(seg); cur += len(seg) / SR
        nstart = src_end if last else max(src_end, ntimes[idx[-1] + 1][0] - 0.06)
    else:
        src = clip_for(i, b)
        if not src:
            sys.exit(f'beat {i} ({b["who"]}: {b["text"][:40]}) has no clip in project.json voice.clips')
        y, cw = process(P(src), os.path.join(W, f'clip_{i:02d}.wav'), b['who'])
        toks = b['text'].split(); tt, _ = align(toks, cw)
        lead = GAP if b['who'] != 'N' else 0.0
        out.append(np.zeros(int(lead * SR), np.float32)); cur += lead
        for k, tk in enumerate(toks):
            cap.append(dict(w=tk, s=round(cur + tt[k][0], 3), e=round(cur + tt[k][1], 3), line=i))
        out.append(y); cur += len(y) / SR
        out.append(np.zeros(int(lead * SR), np.float32)); cur += lead
        i += 1
voice = np.concatenate(out).astype(np.float32)
sf.write(os.path.join(VD, 'voice_final.wav'), voice, SR)
dur = len(voice) / SR
starts = [min(c['s'] for c in cap if c['line'] == li) for li in range(len(B))]
starts[0] = 0.0
win = [(round(starts[k], 3), round(starts[k + 1] if k + 1 < len(starts) else dur + 0.8, 3)) for k in range(len(starts))]
json.dump(cap, open(os.path.join(VD, 'words.json'), 'w'), indent=0)
json.dump(win, open(os.path.join(VD, 'timing.json'), 'w'))
print(f'voice_final.wav {dur:.2f} s, {len(cap)} words, {len(B)} beats')
for k, (s, e) in enumerate(win):
    print(f"B{k:2d} {B[k]['who']:2} {s:7.2f}-{e:7.2f}  {B[k]['text'][:56]}")
