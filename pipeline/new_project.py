"""Create a project folder from a script.
Usage: python pipeline/new_project.py <project_dir> <script.txt> [--title "My Short"]

Script format (one beat per line; blank lines ignored; '#' lines are notes):
    In this town, whatever you do happens to you 24 hours later.
    Mr. Patel honked at a grandma.
    LILY: Miks? Miks? Miks?          <- a character line: SPEAKER: text
Narration lines get speaker N. Character lines get the first letter(s) of the name as speaker id (LILY -> L, JAY -> J);
edit project.json "speakers" afterwards to set each voice's pitch/tempo and caption colour."""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SKILL_DIR, DEFAULT_CONFIG

if len(sys.argv) < 3:
    sys.exit(__doc__)
proj, script = sys.argv[1], sys.argv[2]
title = sys.argv[sys.argv.index('--title') + 1] if '--title' in sys.argv else os.path.basename(os.path.abspath(proj))
for d in ('voice/raw', 'audio', 'renders', 'out'):
    os.makedirs(os.path.join(proj, d), exist_ok=True)
beats, speakers = [], {'N': dict(name='Narrator', cast='HERO', pitch=1.0, tempo=1.0, caption_color='#FFFFFF')}
palette = ['#FF9BC8', '#7AD2FF', '#FFD36B', '#9BFFB0', '#C9A0FF']
for raw in open(script, encoding='utf-8'):
    ln = raw.strip()
    if not ln or ln.startswith('#'):
        continue
    m = re.match(r"^([A-Z][A-Z .'-]{0,20}):\s*(.+)$", ln)
    if m:
        name = m.group(1).strip().title(); sid = name[0]
        while sid in speakers and speakers[sid]['name'] != name:
            sid = name[:len(sid) + 1].upper() if len(sid) < len(name) else sid + '2'
        speakers.setdefault(sid, dict(name=name, cast='BEST_FRIEND', pitch=1.0, tempo=1.0, caption_color=palette[(len(speakers) - 1) % len(palette)]))
        beats.append(dict(who=sid, text=m.group(2).strip()))
    else:
        beats.append(dict(who='N', text=ln))
cfg = json.loads(json.dumps(DEFAULT_CONFIG)); cfg['title'] = title; cfg['speakers'] = speakers
pj = os.path.join(proj, 'project.json')
if not os.path.exists(pj):
    json.dump(cfg, open(pj, 'w', encoding='utf-8'), indent=2)
json.dump(beats, open(os.path.join(proj, 'beats.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
tpl = os.path.join(proj, 'film.py')
if not os.path.exists(tpl):
    shutil.copy(os.path.join(SKILL_DIR, 'templates', 'film_template.py'), tpl)
shutil.copy(script, os.path.join(proj, 'script.txt')) if os.path.abspath(script) != os.path.abspath(os.path.join(proj, 'script.txt')) else None
words = sum(len(b['text'].split()) for b in beats)
who = ', '.join('%s=%s' % (k, v['name']) for k, v in speakers.items())
print('%d beats, %d words, speakers: %s' % (len(beats), words, who))
print(f'next: record/generate the voice (see SKILL.md step 3) or run pipeline/estimate_timing.py {proj} to block the film first')
