"""Placeholder timing before any voice exists: every word gets 60/wpm seconds (+ a pause per sentence end).
Writes voice/timing.json + voice/words.json so the film can be blocked and stills rendered without audio.
Usage: python pipeline/estimate_timing.py <project_dir> [--wpm 190]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import beats

proj = sys.argv[1]
wpm = float(sys.argv[sys.argv.index('--wpm') + 1]) if '--wpm' in sys.argv else 190.0
B = beats(proj); t = 0.0; words = []; starts = []
for i, b in enumerate(B):
    starts.append(t)
    for w in b['text'].split():
        d = 60.0 / wpm * max(0.6, min(1.8, len(w) / 5))
        words.append(dict(w=w, s=round(t, 3), e=round(t + d * 0.85, 3), line=i)); t += d
        if w[-1] in '.!?':
            t += 0.18
    t += 0.12
win = [(starts[i], starts[i + 1] if i + 1 < len(starts) else t + 0.8) for i in range(len(B))]
os.makedirs(os.path.join(proj, 'voice'), exist_ok=True)
json.dump(win, open(os.path.join(proj, 'voice', 'timing.json'), 'w'))
json.dump(words, open(os.path.join(proj, 'voice', 'words.json'), 'w'), indent=0)
print(f'estimated {round(t, 1)} s for {len(words)} words at {wpm:.0f} wpm -> voice/timing.json (replace by running voice.py once audio exists)')
