"""Environment check. Prints OK/WARN/FAIL for everything the pipeline needs. Usage: python pipeline/doctor.py [project_dir]"""
import importlib, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TEX, blender_exe, tool, title_font, font_family

bad = 0
def line(level, what, detail=''):
    global bad
    bad += level == 'FAIL'
    print(f'{level:4}  {what}' + (f'  ({detail})' if detail else ''))

bl = blender_exe()
if bl:
    v = subprocess.run([bl, '-b', '--version'], capture_output=True, text=True).stdout.splitlines()[:1]
    line('OK', 'Blender', f'{bl} {v[0] if v else ""}')
else:
    line('FAIL', 'Blender not found', 'install 4.2+ (4.5 LTS tested) or set RSS_BLENDER')
for t in ('ffmpeg', 'ffprobe'):
    line('OK' if tool(t) else 'FAIL', t, tool(t) or 'install ffmpeg and put it on PATH')
for m, why in (('numpy', 'audio'), ('soundfile', 'audio'), ('scipy', 'audio filters'), ('faster_whisper', 'word timings (voice.py)'), ('PIL', 'contact sheets / font names')):
    try:
        importlib.import_module(m); line('OK', f'python: {m}')
    except Exception:
        line('WARN' if m in ('faster_whisper', 'PIL') else 'FAIL', f'python: {m} missing', f'pip install {"pillow" if m == "PIL" else m.replace("_", "-")} ({why})')
for f in ('faces.png', 'faces_adult.png', 'kid_eyes.png', 'kid_mouth.png', 'adult_eyes.png', 'adult_mouth.png'):
    p = os.path.join(TEX, f)
    line('OK' if os.path.exists(p) else 'FAIL', f'face atlas {f}', '' if os.path.exists(p) else 'run: python pipeline/setup_assets.py')
tex = os.path.exists(os.path.join(TEX, 'asphalt_02_diff_2k.jpg'))
line('OK' if tex else 'WARN', 'ground textures', '' if tex else 'optional: python pipeline/setup_assets.py --textures (flat colours otherwise)')
fp, _ = title_font()
line('OK' if fp else 'WARN', 'caption/title font', f'{fp} -> family "{font_family(fp)}"' if fp else 'set RSS_TITLE_FONT to a bold .ttf (Blender built-in font is used otherwise)')
if len(sys.argv) > 1:
    pj = sys.argv[1]
    for f in ('project.json', 'beats.json', 'film.py', 'voice/timing.json'):
        p = os.path.join(pj, f)
        line('OK' if os.path.exists(p) else 'WARN', f'project: {f}', '' if os.path.exists(p) else 'see SKILL.md step order')
print('\nall good' if not bad else f'\n{bad} problem(s) to fix')
sys.exit(1 if bad else 0)
