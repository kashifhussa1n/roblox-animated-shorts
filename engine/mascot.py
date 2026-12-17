"""The channel's hidden easter egg: the user's meme cat (cat_box_meme.glb, used as-is). Old procedural kitten below kept unused.
Originally: a headphones kitten that sits somewhere in the BACKGROUND of every video
("did anyone notice the cat??" comments). Original build in the style of the meme cat the user picked
(that Sketchfab model is view-only). Fully animated.

hidden_cat(name, loc, rot_z, f0, f1, mode='bob'|'peek'|'walk', scale, end=None, seed)
  bob  - sits and vibes to its headphones: head bob on the beat, ear twitches, tail swish, blinks
  peek - hidden below loc, pops up, looks left/right, ducks back down (repeat every ~3 s)
  walk - trots from loc to end, tail up, then sits and bobs
Keep it small (scale 0.35-0.6) and away from the main action: on a windowsill, fence, roof, behind a bin, under a bench."""
import math, random
from mathutils import Vector
from rig import box, sphere, cylinder, mat, hexcol, empty, FPS
from classic import M, cone, torus

ORANGE, CREAM, PINK, WHITE, EYE = '#e8954a', '#f6dfc0', '#ff7aa8', '#f4f4f6', '#140f0c'


def build_cat(name, loc=(0, 0, 0), rot_z=0.0, scale=0.5):
    C = type('Cat', (), {})()
    C.root = empty(f'{name}_root', loc); C.root.scale = (scale,) * 3; C.root.rotation_euler[2] = math.radians(rot_z)
    C.body = empty(f'{name}_body', (0, 0, 0), C.root)
    fur, cream = M(f'{name}_fur', ORANGE, 0.75), M(f'{name}_cream', CREAM, 0.8)
    # body: chubby sitting loaf + chest + paws
    sphere(f'{name}_torso', 0.42, (0, 0.05, 0.42), fur, C.body, scale=(1.0, 0.95, 1.05))
    sphere(f'{name}_chest', 0.3, (0, -0.2, 0.42), cream, C.body, scale=(0.9, 0.6, 1.0))
    for s in (1, -1):
        sphere(f'{name}_paw{s}', 0.13, (s * 0.17, -0.32, 0.1), cream, C.body, scale=(1, 1.3, 0.8))
        sphere(f'{name}_hip{s}', 0.2, (s * 0.27, 0.12, 0.2), fur, C.body)
    # tail (pivot at the base, swishes)
    C.tail = empty(f'{name}_tailp', (0, 0.42, 0.18), C.body)
    for i in range(6):
        t = i / 5
        sphere(f'{name}_tail{i}', 0.085 - 0.02 * t, (0.12 * math.sin(t * 2.2), 0.1 + 0.13 * i, 0.04 + 0.32 * t * t), fur if i < 5 else cream, C.tail)
    # head (pivot at the neck)
    C.head = empty(f'{name}_head', (0, -0.04, 0.78), C.body)
    sphere(f'{name}_skull', 0.36, (0, 0, 0.26), fur, C.head, scale=(1.12, 0.95, 0.95))
    sphere(f'{name}_muzzle', 0.15, (0, -0.3, 0.16), cream, C.head, scale=(1.2, 0.7, 0.8))
    sphere(f'{name}_nose', 0.035, (0, -0.4, 0.21), M('catnose', PINK, 0.4), C.head, scale=(1.3, 1, 0.8))
    # big glossy meme eyes + highlights; the lids are for blinking
    C.lids = []
    for s in (1, -1):
        sphere(f'{name}_eye{s}', 0.105, (s * 0.15, -0.29, 0.3), mat('cateye', hexcol(EYE), 0.05), C.head, scale=(1, 0.6, 1.1))
        sphere(f'{name}_hl{s}', 0.03, (s * 0.15 + 0.03, -0.355, 0.35), mat('cathl', hexcol('#ffffff'), 0.1, emit=2.0), C.head)
        lid = sphere(f'{name}_lid{s}', 0.112, (s * 0.15, -0.285, 0.3), fur, C.head, scale=(0.01, 0.01, 0.01))
        C.lids.append(lid)
    C.ears = []
    for s in (1, -1):
        e = empty(f'{name}_earp{s}', (s * 0.22, 0, 0.5), C.head)
        cone(f'{name}_ear{s}', 0.12, 0.24, (0, 0, 0.08), (0, s * -12, 0), fur, e, verts=12)
        cone(f'{name}_earin{s}', 0.07, 0.15, (0, -0.035, 0.06), (0, s * -12, 0), M('catearin', '#f3a6b8', 0.6), e, verts=10)
        C.ears.append(e)
    # pink bow + white headphones
    for s in (1, -1):
        sphere(f'{name}_bow{s}', 0.08, (0.2 + s * 0.07, -0.18, 0.55), M('catbow', PINK, 0.4), C.head, scale=(1, 0.5, 0.7))
    sphere(f'{name}_bowk', 0.035, (0.2, -0.2, 0.55), M('catbow', PINK, 0.4), C.head)
    hp = M('cathp', WHITE, 0.3)
    for i in range(41):                                   # band: arc over the top, ear cup to ear cup
        a = math.pi * i / 40
        sphere(f'{name}_hpband{i}', 0.045, (0.41 * math.cos(a), 0.0, 0.24 + 0.4 * math.sin(a)), hp, C.head)
    for s in (1, -1):
        cylinder(f'{name}_hpcup{s}', 0.14, 0.12, (s * 0.41, 0.0, 0.24), hp, C.head, verts=28, bevel=0.03, rot=(0, 90, 0))
        cylinder(f'{name}_hppad{s}', 0.11, 0.04, (s * 0.35, 0.0, 0.24), M('cathppad', '#d9d9de', 0.6), C.head, verts=24, bevel=0.01, rot=(0, 90, 0))
    return C


def _key(o, f, path):
    o.keyframe_insert(path, frame=f)


import os
CAT_GLB = os.environ.get('RSS_MASCOT_GLB', '')   # optional: your own mascot .glb, imported as-is; empty = the built-in procedural kitten


def meme_cat(name, loc=(0, 0, 0), rot_z=0.0, height=0.55):
    if not CAT_GLB or not os.path.exists(CAT_GLB):         # no custom mascot: build the procedural kitten instead
        root = empty(f'{name}_root', loc); root.rotation_euler[2] = math.radians(rot_z)
        body = empty(f'{name}_body', (0, 0, 0), root)
        k = build_cat(f'{name}_kit', (0, 0, 0), 0.0, height)
        (k.root if hasattr(k, 'root') else k).parent = body
        return root, body
    """the user's chosen meme cat, imported exactly as-is (own mesh + photo texture), normalised to `height` metres.
    Returns (root, body): animate root for position/turning, body for bounce / tilt / squash."""
    import bpy
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=CAT_GLB)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    k = height / max(1e-6, mx.z - mn.z)
    root = empty(f'{name}_root', loc); root.rotation_euler[2] = math.radians(rot_z)
    body = empty(f'{name}_body', (0, 0, 0), root)
    for o in meshes:                                       # bake into the body empty, feet at z=0, centred
        mw = o.matrix_world.copy()
        o.parent = body
        o.matrix_parent_inverse.identity()
        from mathutils import Matrix
        o.matrix_basis = Matrix.Scale(k, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))) @ mw
    for o in new:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    return root, body


def hidden_cat(name, loc, rot_z=0.0, f0=1, f1=240, mode='bob', scale=0.5, end=None, seed=0, bpm=110):
    """the easter-egg cat (the user's meme cat model, as-is) placed in the background and animated.
    scale ~ height in metres (0.35-0.6). modes: bob | peek | walk"""
    root, body = meme_cat(name, loc, rot_z, height=scale)
    rnd = random.Random(seed)
    beat = FPS * 60.0 / bpm
    base = Vector(loc)
    for o in (root, body):
        o.rotation_mode = 'XYZ'
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / FPS
        ph = (f - f0) / beat * 2 * math.pi
        hop = max(0.0, math.sin(ph))
        pos = Vector(base); yaw = rot_z; tilt = 0.0; sq = 1.0
        if mode == 'bob':                                  # vibing: little hops on the beat, side sway, squash
            pos.z += 0.06 * scale * hop
            tilt = 9 * math.sin(ph / 2)
            sq = 1.0 + 0.07 * (hop - 0.5)
        elif mode == 'peek':                               # hidden -> pops up -> looks L/R -> ducks
            cyc = (t % 3.2) / 3.2
            up = 0.0 if cyc < 0.15 else (min(1, (cyc - 0.15) / 0.07) if cyc < 0.78 else max(0, 1 - (cyc - 0.78) / 0.07))
            pos.z = base.z - (1 - up) * 1.05 * scale
            yaw = rot_z + (math.sin((cyc - 0.25) * 2 * math.pi * 1.4) * 32 if 0.25 < cyc < 0.72 else 0)
            tilt = 6 * math.sin(t * 5) * up
        elif mode == 'walk' and end is not None:           # waddle from loc to end, then vibe
            u = min(1.0, t / max(0.1, (f1 - f0) / FPS * 0.6))
            pos = base.lerp(Vector(end), u)
            if u < 1:
                pos.z += 0.03 * scale * abs(math.sin(t * 10))
                tilt = 12 * math.sin(t * 10)
                d = Vector(end) - base
                yaw = math.degrees(math.atan2(d.x, -d.y))
            else:
                pos.z += 0.05 * scale * hop; tilt = 8 * math.sin(ph / 2)
        root.location = pos; root.rotation_euler = (0, 0, math.radians(yaw))
        body.rotation_euler = (0, math.radians(tilt), 0); body.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
        root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
        body.keyframe_insert('rotation_euler', frame=f); body.keyframe_insert('scale', frame=f)
    return root
