"""Starter film: renders ANY beats.json out of the box (auto-blocking), so a new project produces a watchable draft at once.
Then replace the auto-blocking loop with real, story-specific scenes (see references/film-recipes.md).

Run through the pipeline:  python <skill>/pipeline/render.py <project> stills|anim
Direct:  blender -b -P film.py -- <project_dir> <out_dir> [stills|keys:f,f|anim|probe:f,f]"""
import os, sys, json, math, random
ENGINE = os.environ.get('RSS_ENGINE') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine')
sys.path.insert(0, ENGINE)
import bpy
import film
from film import *                      # F, WF, shot, mk, act, walk_to, vis, vis_obj, ftext, talk_sync, hold_prop, keyloc ...
import town, town2, sets as KS
from mascot import hidden_cat

film.setup()
CFG = json.load(open(os.path.join(film.PROJECT, 'project.json'), encoding='utf-8'))
SPK = CFG.get('speakers', {})
NB_ = len(film.T)

# ------------------------------------------------------------------ sets (keep every set 100+ m apart on X)
town.ground(size=3200)
NB, BED = 0, 1200
town2.neighborhood(NB, hero_x=0)            # ~80 instanced houses, lawns, fences, cars, lamps, trees, hills
H = KS.bedroom_hall(BED)                    # bedroom + hallway + little-sister room (door hinges in H['door'], H['ldoor'])

# ------------------------------------------------------------------ cast (outdoors scale 1, indoors k=0.85 so rooms read bigger)
hero_out = mk(SPK.get('N', {}).get('cast', 'HERO'), 'hero_out', (0, 15.4, 0.3), 0, face='smug')
hero_in = mk(SPK.get('N', {}).get('cast', 'HERO'), 'hero_in', (BED + 0.5, -1.0, 0), 0, face='smug', k=0.85)
others = {sid: mk(s.get('cast', 'BEST_FRIEND'), f'spk_{sid}', (BED + 2.2, -1.4, 0), -25, face='happy', k=0.85)
          for sid, s in SPK.items() if sid != 'N'}
walkers = [mk('SHOPKEEPER', 'w1', (-14, 6.6, 0.3), 90), mk('POPULAR_GIRL', 'w2', (8, 6.4, 0.3), -90), mk('COP', 'w3', (-4, -6.6, 0.3), 90)]

EXPRS = ['smug', 'happy_talk', 'shocked', 'sus', 'grin', 'worried', 'joy', 'sad']          # a new face every sentence
POSES = ['cross_arms', 'present', 'shrug', 'think', 'point', 'hands_head', 'cheer', 'rest']
ranges = {n: [] for n in L}
for b in range(NB_):
    f0, f1 = F(b, 0), F(b, 1)
    who = film.BEATS[b]['who'] if b < len(film.BEATS) else 'N'
    if b == 0:                                                         # hook: town aerial -> street life
        fm = F(0, 0.55)
        for i, W in enumerate(walkers):
            a = W.root.location.copy(); d = 1 if W.root.rotation_euler[2] > 0 else -1
            walk_to(W, f0, f1, tuple(a), (a.x + d * 4, a.y, a.z), 90 if d > 0 else -90, [(f0, 'rest', 'happy'), (F(0, 0.5), 'wave', 'joy')], ph=i * 0.3)
            ranges[W.name].append((f0, f1))
        shot(f0, fm, (-34, -40, 34), (-14, -5, 12), (0, 10, 2), (0, 11, 1.5), 20, 22, 0.15, 'B0 aerial', whip=False)
        shot(fm + 1, f1, (-3.5, -1.2, 1.5), (-1.5, -1.0, 1.6), (6, 6.6, 1.4), (7, 6.6, 1.6), 28, 28, 0.2, 'B0 street')
    elif who != 'N' and who in others:                                 # a character speaks: close-up + lip-sync
        A = others[who]
        act(A, f0, f1, [(f0, 'present', 'happy_talk'), (F(b, 0.5), 'bounce'), (F(b, 0.75), 'rest', 'grin')], (BED + 2.2, -1.4, 0), -25)
        talk_sync(A, b)
        ranges[A.name].append((f0, f1))
        shot(f0, f1, (BED + 1.5, -3.6, 1.35), (BED + 1.55, -3.4, 1.35), (BED + 2.2, -1.4, 1.15), (BED + 2.2, -1.4, 1.15), 28, 30, 0.15, f'B{b} {who} speaks')
    elif b % 2 == 1:                                                   # narrator beat on the porch
        e, p = EXPRS[b % len(EXPRS)], POSES[b % len(POSES)]
        act(hero_out, f0, f1, [(f0, p, e), (F(b, 0.5), 'nod')], (0, 15.4, 0.3), 0)
        ranges['hero_out'].append((f0, f1))
        shot(f0, f1, (0.4, 10.8, 2.0), (0.3, 12.0, 2.05), (0, 15.4, 1.65), (0, 15.4, 1.75), 24, 28, 0.2, f'B{b} porch')
    else:                                                              # narrator beat in the bedroom
        e, p = EXPRS[(b + 3) % len(EXPRS)], POSES[(b + 2) % len(POSES)]
        act(hero_in, f0, f1, [(f0, p, e), (F(b, 0.6), 'bounce')], (BED + 0.5, -1.0, 0), 0)
        ranges['hero_in'].append((f0, f1))
        shot(f0, f1, (BED + 0.9, -4.0, 1.7), (BED + 0.8, -3.6, 1.7), (BED + 0.5, -1.0, 1.5), (BED + 0.5, -1.0, 1.6), 24, 26, 0.2, f'B{b} bedroom')
for n, A in L.items():
    vis(A, *(ranges[n] or [(0, 0)]))

# ------------------------------------------------------------------ hidden mascot (an easter egg in every video)
hidden_cat('egg_street', (-21.4, 8.95, 0.88), rot_z=-10, f0=1, f1=END(), mode='bob', scale=0.36, seed=1)
hidden_cat('egg_bedroom', (BED - 4.78, -2.6, 2.03), rot_z=80, f0=1, f1=END(), mode='bob', scale=0.3, seed=3)

film.finish()
film.render()
