"""One-time setup: generate the face atlases (procedural, no downloads) and optionally fetch 3 CC0 ground textures
from Poly Haven (asphalt, concrete pavement, grass). Without textures the engine uses flat colours.
Usage: python pipeline/setup_assets.py [--textures]"""
import os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ENGINE, TEX, blender_exe

os.makedirs(TEX, exist_ok=True)
bl = blender_exe()
if not bl:
    sys.exit('Blender not found. Install Blender 4.2+ (4.5 LTS recommended) or set RSS_BLENDER to blender(.exe).')
jobs = [('faces.py', os.path.join(TEX, 'faces.png'), []), ('faces.py', os.path.join(TEX, 'faces_adult.png'), ['--adult']),
        ('faces2.py', os.path.join(TEX, 'kid'), []), ('faces2.py', os.path.join(TEX, 'adult'), ['--adult'])]
for script, out, extra in jobs:
    probe = out if out.endswith('.png') else out + '_eyes.png'
    if os.path.exists(probe):
        print('ok  ', probe); continue
    print('make', probe)
    r = subprocess.run([bl, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(ENGINE, script), '--', out] + extra,
                       cwd=ENGINE, capture_output=True, text=True)
    if r.returncode or not os.path.exists(probe):
        print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(f'face atlas failed: {script}')

if '--textures' in sys.argv:
    base = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{n}/{n}_{s}_2k.jpg'
    for n in ('asphalt_02', 'concrete_pavement', 'leafy_grass'):
        for s in ('diff', 'rough', 'nor_gl'):
            dst = os.path.join(TEX, f'{n}_{s}_2k.jpg')
            if os.path.exists(dst):
                continue
            url = base.format(n=n, s=s)
            print('get ', url)
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'roblox-story-shorts-setup'})
                with urllib.request.urlopen(req, timeout=60) as r, open(dst, 'wb') as f:
                    f.write(r.read())
            except Exception as e:
                print('     skipped (flat colour fallback will be used):', e)
print('setup done ->', TEX)
