"""Run the project's film.py in Blender.
  python pipeline/render.py <project> stills              one half-res frame per shot -> renders/stills (+ contact sheets)
  python pipeline/render.py <project> keys 120,480         chosen frames at half res -> renders/keys
  python pipeline/render.py <project> probe 120,480        print which actors are visible + camera position (no render)
  python pipeline/render.py <project> anim [--workers 2]   full-res frames -> renders/frames (resumable; workers share the range)
Shows a live progress bar for anim. Blender's own log goes to renders/<mode>.log"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ENGINE, blender_exe, load_project

proj = os.path.abspath(sys.argv[1]); mode = sys.argv[2] if len(sys.argv) > 2 else 'stills'
arg = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else ''
cfg = load_project(proj)
workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else int(cfg['render'].get('workers', 2))
bl = blender_exe() or sys.exit('Blender not found (set RSS_BLENDER)')
film = os.path.join(proj, 'film.py')
env = dict(os.environ, RSS_ENGINE=ENGINE, RSS_PROJECT=proj)
out = os.path.join(proj, 'renders', {'stills': 'stills', 'keys': 'keys', 'fullkeys': 'keys', 'probe': 'keys', 'anim': 'frames', 'save': 'blend'}[mode])
os.makedirs(out, exist_ok=True)
bmode = mode if mode in ('stills', 'anim', 'save') else f'{mode}:{arg}'
cmd = lambda: [bl, '-b', '--python-exit-code', '1', '-P', film, '--', proj, out, bmode]
log = os.path.join(proj, 'renders', f'{mode}.log')
T = json.load(open(os.path.join(proj, 'voice', 'timing.json')))
end = int(round(T[-1][1] * 30)) + 1

if mode != 'anim':
    print('building scene + rendering (the first run of a big town can take several minutes)...')
    r = subprocess.run(cmd(), env=env, stdout=open(log, 'w'), stderr=subprocess.STDOUT)
    txt = open(log, encoding='utf-8', errors='replace').read()
    if r.returncode:
        tb = txt[txt.rfind('Traceback'):] if 'Traceback' in txt else txt[-2500:]
        sys.exit('Blender failed:\n' + tb)
    for ln in txt.splitlines():
        if ln.startswith(('PROBE', '[film] WARNING', '[look]')):
            print(ln)
    if mode == 'stills':
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'sheet.py'), out])
    print('done ->', out)
    sys.exit(0)

procs = [subprocess.Popen(cmd(), env=env, stdout=open(log.replace('.log', f'_{k}.log'), 'w'), stderr=subprocess.STDOUT) for k in range(workers)]
t0 = time.time(); n0 = None
while True:
    done = len([f for f in os.listdir(out) if f.endswith('.png') and os.path.getsize(os.path.join(out, f)) > 0])
    n0 = done if n0 is None else n0
    el = time.time() - t0; rate = (done - n0) / el if el > 30 and done > n0 else 0
    eta = time.strftime('%H:%M:%S', time.gmtime((end - done) / rate)) if rate else '--:--:--'
    w = 40; fill = int(w * done / end)
    print(f"\r[{'#' * fill}{'-' * (w - fill)}] {100 * done / end:5.1f}%  {done}/{end} frames  ETA {eta}   ", end='', flush=True)
    alive = [p for p in procs if p.poll() is None]
    if not alive:
        break
    time.sleep(5)
print()
bad = [p.returncode for p in procs if p.returncode]
missing = [f for f in range(1, end + 1) if not os.path.exists(os.path.join(out, f'{f:04d}.png')) or os.path.getsize(os.path.join(out, f'{f:04d}.png')) == 0]
if bad or missing:
    sys.exit(f'render incomplete: exit codes {bad}, {len(missing)} missing/empty frames (rerun the same command to resume; delete 0-byte pngs first)')
print('all frames rendered ->', out)
