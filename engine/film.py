"""Film helpers shared by every short: beat timing, cameras/shots, actors, visibility, acting, props, finishing + render modes.

Typical film script (see templates/film_template.py):

    import film
    from film import *
    film.setup()                                   # reads CLI args + <project>/voice/{timing,words}.json
    ... build sets, mk() actors, act()/walk_to(), shot() ...
    film.finish(); film.render()

Conventions: metres, Z up, 30 fps, characters face -Y at rot 0 (rot 90 faces +X, 180 faces +Y, -90 faces -X).
Beat b covers voice-timing window T[b]; F(b, frac) is the frame at that fraction of the beat."""
import sys, os, json, math, random
import bpy
from mathutils import Vector
from rig import *
from classic import U
from acting2 import perform, lipsync, POSES, OVERLAYS

ARGS = []; OUT = ''; MODE = 'stills'; PROJECT = ''
T = []; WORDS = []; BEATS = []
SHOTS = []; PUNCH = []; EVENTS = {'knocks': []}; EMO = [False]; L = {}
cam = None
FR = lambda sec: int(round(sec * FPS)) + 1


def setup(project=None, samples_stills=20, samples_final=32):
    """parse `blender -b -P film.py -- <project_dir> <out_dir> [mode]`, load timing/words, reset the scene, make the camera.
    modes: stills | keys:f,f | fullkeys:f,f | anim | anim:a-b | probe:f,f | save"""
    global ARGS, OUT, MODE, PROJECT, T, WORDS, BEATS, cam
    ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    PROJECT = project or (ARGS[0] if ARGS else os.getcwd())
    OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(PROJECT, 'renders', 'stills')
    MODE = ARGS[2] if len(ARGS) > 2 else 'stills'
    vd = os.path.join(PROJECT, 'voice')
    T = [tuple(x) for x in json.load(open(os.path.join(vd, 'timing.json')))]
    wp = os.path.join(vd, 'words.json')
    WORDS = json.load(open(wp)) if os.path.exists(wp) else []
    bp = os.path.join(PROJECT, 'beats.json')
    BEATS = json.load(open(bp, encoding='utf-8')) if os.path.exists(bp) else []
    full = MODE.startswith('fullkeys')
    if full:
        MODE = MODE[4:]
    reset_scene(samples=samples_stills if MODE in ('stills',) or MODE.startswith('keys') and not full else samples_final)
    if (MODE == 'stills' or MODE.startswith('keys')) and not full:
        bpy.context.scene.render.resolution_percentage = 50
    world_toon_sky()
    sun((48, 0, -28), 3.8, color=(1.0, 0.95, 0.86), angle=0.9)
    cam = camera(lens=24, fstop=5.6)
    return cam


# ------------------------------------------------------------------ timing
def F(b, frac):
    s, e = T[b]; return int(round((s + (e - s) * frac) * FPS)) + 1


def WF(b, token, k=0, end=False):
    """frame of the k-th word in beat b containing `token` (falls back to the beat midpoint without word timings)"""
    c = [w for w in WORDS if w['line'] == b and token.lower() in w['w'].lower()]
    if not c:
        return F(b, 0.5)
    w = c[min(k, len(c) - 1)]
    return FR(w['e'] if end else w['s'])


def words_of(b, i0=0, i1=None):
    return [w for w in WORDS if w['line'] == b][i0:i1]


def END():
    return F(len(T) - 1, 1)


# ------------------------------------------------------------------ camera
def _cam_frames(f0, f1, p0, p1, t0, t1, lens0, lens1, shake, whip):
    for f in range(f0, f1 + 1):
        u = ease((f - f0) / max(1, f1 - f0))
        loc = Vector(lerp(p0, p1, u)); tgt = Vector(lerp(t0, t1, u))
        cam.location = loc; look_at(cam, tgt)
        tt = f / FPS
        cam.rotation_euler.x += math.radians(noise1(tt * 1.3, 1) * shake)
        cam.rotation_euler.z += math.radians(noise1(tt * 1.1, 4) * shake)
        if whip and f - f0 < 4:
            cam.rotation_euler.z += math.radians(14 * (1 - (f - f0) / 4) ** 2)
        lens = lerp(lens0, lens1, u)
        for p in PUNCH:
            if -1 <= f - p <= 10 and f0 <= p <= f1:
                lens *= 1 + 0.35 * math.exp(-(((f - p) / 3.2) ** 2))
        cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
        cam.data.dof.focus_distance = (loc - tgt).length; cam.data.dof.keyframe_insert('focus_distance', frame=f)


def shot(f0, f1, p0, p1, t0, t1, lens0=24, lens1=None, shake=0.25, label='', whip=None):
    """camera move from p0->p1 looking t0->t1 over frames [f0, f1]. Shots must tile the timeline without gaps.
    Comedy half: small whip-pan into each shot; set EMO[0] = True for the emotional half (no whips, half shake)."""
    lens1 = lens1 or lens0
    if whip is None:
        whip = not EMO[0]
    _cam_frames(f0, f1, p0, p1, t0, t1, lens0, lens1, shake if not EMO[0] else shake * 0.5, whip)
    SHOTS.append((f0, f1, label))


# ------------------------------------------------------------------ actors
def mk(maker, name, loc=(0, 0, 0), rot=0.0, scale=None, face='neutral', k=1.0):
    """maker: a cast.py key ('HERO', 'MOM', ...) or a callable(name, loc, rot, face, scale) -> Actor.
    k scales the actor relative to its default size (use ~0.85 indoors so rooms read bigger)."""
    import cast
    A = cast.make(maker, name, loc, rot, face=face, scale=scale, k=k) if isinstance(maker, str) else maker(name, loc, rot, face, scale)
    L[name] = A
    A.scale_ = A.root.scale[0]
    return A


def _ranges_keys(objs, ranges):
    """hide_render keys from merged ranges (adjacent / overlapping ranges are safe)"""
    ranges = sorted(ranges)
    bounds = sorted({1} | {a for a, b in ranges} | {b + 1 for a, b in ranges})
    for o in objs:
        for f in bounds:
            o.hide_render = not any(a <= f <= b for a, b in ranges); o.keyframe_insert('hide_render', frame=f)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def vis(A, *ranges):
    """actor renders only inside the given (f0, f1) frame ranges. Held props (hold_prop) keep their own visibility."""
    _ranges_keys([o for o in [A.root] + list(A.root.children_recursive) if o.type != 'EMPTY' and 'prop' not in o], ranges)


def vis_obj(o, *ranges):
    _ranges_keys([o] + list(o.children_recursive), ranges)


SIT = dict(leg_l=(-90, 0, 0), leg_r=(-90, 0, 0))


def _sitify(beats):
    out = []
    for b in beats:
        p = b[1]
        if isinstance(p, str) and p in OVERLAYS:
            out.append(b); continue
        d = dict(POSES[p]) if isinstance(p, str) else dict(p)
        d.update(SIT)
        out.append((b[0], d) + tuple(b[2:]))
    return out


def act(A, f0, f1, beats, loc, rot, sit=None, ph=0.0, energy=1.0):
    """hold the actor at loc/rot over [f0, f1] and play acting beats [(frame, pose|overlay|dict, expression), ...].
    sit = seat height in metres (couch 0.47, chair 0.5, bench 0.48 + ground, floor 0.3)."""
    x, y, z = loc
    if sit is not None:
        z = sit - 2 * U * A.scale_
        beats = _sitify(beats)
    A.root.location = (x, y, z); A.root.keyframe_insert('location', frame=f0)
    perform(A, f0, f1, beats, ph=ph, energy=energy, rot=rot, base=SIT if sit is not None else None)


def walk_to(A, f0, f1, a, b, rot, beats=None, speed=1.0, ph=0.0, run_=False):
    """walk (or run) in a straight line a->b; rot must match the travel direction (see conventions)"""
    perform(A, f0, f1, beats or [(f0, 'rest', 'neutral')], path=(a, b), walk_speed=speed * (1.8 if run_ else 1.0), rot=rot, ph=ph)


def talk_sync(A, b, i0=0, i1=None, rest=None, shapes=('talk', 'talk_wide')):
    """lip-sync the actor to words i0..i1 of beat b (crying: shapes=('o', 'wavy'), rest='wavy')"""
    ws = words_of(b, i0, i1)
    if ws:
        lipsync(A, ws, FR(ws[0]['s']) - 1, FR(ws[-1]['e']) + 2, rest=rest, shapes=shapes)


def hold_prop(o, A, arm='arm_r', loc=(0, -0.12, -0.72), rot=(0, 0, 0)):
    """parent a prop to a hand (arm_r / arm_l / torso). Give it its own vis_obj() ranges."""
    o.parent = getattr(A, arm); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    for ob in [o] + list(o.children_recursive):
        ob['prop'] = 1
    return o


def blush(A, f_on, f_off=None):
    g = empty(f'{A.name}_blush', (0, -A.hr - 0.015, 0.0), A.head)
    m = mat('blushm', hexcol('#ff3b3b'), 0.5, emit=0.6, alpha=0.75)
    zc = A.hh * 0.32 if hasattr(A, 'hh') else 0.18
    for s in (1, -1):
        sphere(f'{A.name}_blush{s}', 0.075, (s * 0.17, 0, zc), m, g, scale=(1.3, 0.25, 0.8))
    keyscale(g, 1, 0.0); keyscale(g, f_on - 1, 0.0); keyscale(g, f_on + 4, 1.0)
    if f_off:
        keyscale(g, f_off, 1.0); keyscale(g, f_off + 4, 0.0)
    return g


# ------------------------------------------------------------------ keys + text
def keyrot(o, f, deg, axis=2):
    o.rotation_euler[axis] = math.radians(deg); o.keyframe_insert('rotation_euler', index=axis, frame=f)


def keyloc(o, f, loc):
    o.location = loc; o.keyframe_insert('location', frame=f)


def keyscale(o, f, s):
    o.scale = (s, s, s) if not hasattr(s, '__len__') else s; o.keyframe_insert('scale', frame=f)


def ftext(name, txt, loc, f0, dur=34, color='#ffd000', size=0.4, rise=0.25, punch=True):
    """3D pop-up word (HONK!, SPLASH!) that faces the camera; adds a crash-zoom punch"""
    float_text(name, txt, loc, f0, f0 + dur, color=color, size=size, rise=rise, face_cam=cam)
    if punch:
        PUNCH.append(f0)


def knock_event(f):
    EVENTS['knocks'].append(int(f))


# ------------------------------------------------------------------ finishing
def finish(look_grade=True):
    """motion blur only inside shots (none on the frames around cuts), hard camera cuts, held actor roots,
    then the warm look. Writes <project>/voice/film_events.json (shots + knocks) for the mixer."""
    sc = bpy.context.scene
    sc.render.motion_blur_position = 'START'
    for (a, b, l) in SHOTS:
        for fz in (a - 1, a, b, b + 1):
            sc.render.motion_blur_shutter = 0.0; sc.render.keyframe_insert('motion_blur_shutter', frame=fz)
        sc.render.motion_blur_shutter = 0.3; sc.render.keyframe_insert('motion_blur_shutter', frame=b + 2)
    if sc.animation_data and sc.animation_data.action:
        for fc in sc.animation_data.action.fcurves:
            if fc.data_path == 'render.motion_blur_shutter':
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    ends = {b for (_, b, _) in SHOTS} | {a - 1 for (a, _, _) in SHOTS}
    for idb in (cam, cam.data):
        ad = idb.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = 'CONSTANT' if int(round(k.co.x)) in ends else 'LINEAR'
    for A in L.values():
        ad = A.root.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                if fc.data_path in ('location', 'rotation_euler'):
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    # timeline sanity: shots must tile 1..END without gaps or overlaps
    sh = sorted(SHOTS)
    for (a0, b0, l0), (a1, b1, l1) in zip(sh, sh[1:]):
        if a1 > b0 + 1 or a1 < b0:                       # touching (shared boundary frame) is fine
            print(f'[film] WARNING shot gap/overlap between "{l0}" (ends {b0}) and "{l1}" (starts {a1})')
    vd = os.path.join(PROJECT, 'voice')
    json.dump(dict(shots=SHOTS, knocks=sorted(set(EVENTS['knocks']))), open(os.path.join(vd, 'film_events.json'), 'w'))
    if look_grade:
        import look
        look.apply(sc)


def render(end=None):
    sc = bpy.context.scene
    end = end or END()
    os.makedirs(OUT, exist_ok=True)
    if MODE.startswith('keys'):
        for fm in [int(x) for x in MODE.split(':')[1].split(',')]:
            sc.frame_set(fm); sc.render.filepath = os.path.join(OUT, f'{fm:05d}.png')
            bpy.ops.render.render(write_still=True)
    elif MODE == 'stills':
        for f0_, f1_, lab in SHOTS:
            fm = (f0_ + f1_) // 2
            sc.frame_set(fm); sc.render.filepath = os.path.join(OUT, f'{fm:05d}.png')
            bpy.ops.render.render(write_still=True)
        json.dump(SHOTS, open(os.path.join(OUT, 'shots.json'), 'w'))
    elif MODE.startswith('probe:'):
        for fm in [int(x) for x in MODE.split(':')[1].split(',')]:
            sc.frame_set(fm)
            names = [n for n, A in L.items() if any(not o.hide_render for o in A.root.children_recursive if o.type == 'MESH')]
            print('PROBE', fm, 'visible actors:', names, 'camera:', tuple(round(v, 2) for v in cam.matrix_world.translation))
    elif MODE == 'save':
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'film.blend'))
    else:
        # anim / anim:a-b. Several processes may render the same range: placeholders + no-overwrite share the work.
        sc.render.use_overwrite = False; sc.render.use_placeholder = True
        rgs = [(1, end)] if MODE == 'anim' else [tuple(int(x) for x in rg.split('-')) for rg in MODE.split(':')[1].split(',')]
        for a, b in rgs:
            sc.frame_start, sc.frame_end = a, b; sc.render.filepath = os.path.join(OUT, '')
            bpy.ops.render.render(animation=True)
