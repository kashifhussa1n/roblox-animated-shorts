"""Classic blocky Roblox-style characters (one shared body, can-shaped head, tiny faces,
layered clothing). Same pivot names as rig/avatar so every animation helper works."""
import bpy, math, os, random
import numpy as np
from mathutils import Euler, Vector
from rig import Actor, empty, box, cylinder, sphere, mat, gloss, hexcol, face_material, set_face, FACE, TEX, load_font, SKILL_DIR

U = 0.42                    # one "stud" block unit
BEV = 0.025                 # crisp, slightly softened edges


def M(name, col, rough=0.62, **k):
    return mat(name, hexcol(col), rough, **k)


def _link_new(o, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    for c in o.users_collection:
        c.objects.unlink(o)
    bpy.context.collection.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


def cone(name, r, h, loc, rot, material, parent, verts=8, r2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h)
    o = _link_new(bpy.context.active_object, parent, loc, rot); o.name = name
    o.data.materials.append(material); o.data.shade_smooth()
    return o


def torus(name, R, r, loc, rot, material, parent, seg=32):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=10)
    o = _link_new(bpy.context.active_object, parent, loc, rot); o.name = name
    o.data.materials.append(material); o.data.shade_smooth()
    return o


# ------------------------------------------------------------------ character
def classic(name, skin='#f2c39b', shirt='#3f6fe0', pants='#3a4256', shoes='#2a2a30', sole='#ffffff',
            sleeves='short', hair='#2a1d17', hair_style='side', scale=1.0, loc=(0, 0, 0), rot_z=0.0,
            build='normal', layers=(), pants_mat=None, shirt_mat=None, face='neutral', atlas='faces.png'):
    A = Actor(); A.name = name
    ms, mskin, mp = (shirt_mat or M(f'{name}_shirt', shirt)), M(f'{name}_skin', skin, 0.55), (pants_mat or M(f'{name}_pants', pants))
    msh, mso = M(f'{name}_shoes', shoes, 0.5), M(f'{name}_sole', sole, 0.5)
    wide = {'normal': 1.0, 'wide': 1.22, 'slim': 0.9}[build]
    A.root = empty(f'{name}_root', loc); A.root.scale = (scale,) * 3; A.root.rotation_euler[2] = math.radians(rot_z)
    A.hips = empty(f'{name}_hips', (0, 0, 2 * U), A.root)
    A.hips_z = 2 * U
    # legs: pants + shoe band + sole stripe
    A.leg_l = empty(f'{name}_leg_l', (U / 2 * wide, 0, 0), A.hips); A.leg_r = empty(f'{name}_leg_r', (-U / 2 * wide, 0, 0), A.hips)
    for leg, s in ((A.leg_l, 'l'), (A.leg_r, 'r')):
        box(f'{name}_pant_{s}', (U * wide - 0.005, U, 2 * U - 0.16), (0, 0, -U + 0.08 - 0.0), mp, leg, BEV)
        box(f'{name}_shoe_{s}', (U * wide + 0.01, U + 0.03, 0.13), (0, -0.01, -2 * U + 0.1), msh, leg, BEV)
        box(f'{name}_sole_{s}', (U * wide + 0.02, U + 0.04, 0.04), (0, -0.01, -2 * U + 0.02), mso, leg, 0.012)
    # torso
    A.torso = empty(f'{name}_torso', (0, 0, 0), A.hips)
    A.tw = 2 * U * wide
    box(f'{name}_body', (A.tw, U, 2 * U), (0, 0, U), ms, A.torso, BEV)
    # arms (pivot at shoulder): sleeve + skin forearm
    sx = A.tw / 2 + U / 2
    A.arm_l = empty(f'{name}_arm_l', (sx, 0, 2 * U - 0.08), A.torso); A.arm_r = empty(f'{name}_arm_r', (-sx, 0, 2 * U - 0.08), A.torso)
    slen = {'short': 0.34, 'long': 0.6, 'full': 0.84, 'none': 0.0}[sleeves]
    for arm, s in ((A.arm_l, 'l'), (A.arm_r, 'r')):
        top = 0.08
        if slen:
            box(f'{name}_sleeve_{s}', (U, U, slen), (0, 0, top - slen / 2), ms, arm, BEV)
        rest = 2 * U - slen
        if rest > 0.01:
            box(f'{name}_hand_{s}', (U - 0.006, U - 0.006, rest), (0, 0, top - slen - rest / 2), mskin, arm, BEV)
    # head: rounded can, tiny projected face
    A.neck = empty(f'{name}_neck', (0, 0, 2 * U), A.torso)
    A.head = empty(f'{name}_head', (0, 0, 0), A.neck)
    hr, hh = 0.29, 0.54
    A.hr, A.hh = hr, hh
    from rig import face_material_layered
    A.face_mat = face_material_layered(f'{name}_facemat', hexcol(skin), 'adult' if 'adult' in atlas else 'kid')
    A.face_kind = 'adult' if 'adult' in atlas else 'kid'
    A.layered = True
    cylinder(f'{name}_skull', hr, hh, (0, 0, hh / 2 + 0.02), A.face_mat, A.head, verts=40, bevel=0.11)
    A.top = hh + 0.02
    A.front = -hr
    from rig import set_expr, EXPR
    set_expr(A, 1, face if face in EXPR else 'neutral')
    _hair(A, hair_style, hair)
    for L in layers:
        L(A)
    A.base_scale = scale
    return A


# ------------------------------------------------------------------ hair (chunky simple shapes)
def _hair(A, style, col):
    if style in (None, 'bald'):
        return
    m = M(f'{A.name}_hair', col, 0.55)
    hr, top, n = A.hr, A.top, A.name
    def cap(z=-0.07, sz=0.62):
        o = sphere(f'{n}_hcap', hr + 0.02, (0, 0.02, top + z + 0.04), m, A.head, scale=(1, 1, sz * 0.8)); return o
    if style == 'side':            # neat side part
        cap(); box(f'{n}_hpart', (0.5, 0.2, 0.12), (0.05, -0.2, top - 0.03), m, A.head, 0.05, rot=(-15, 0, -8))
        box(f'{n}_hback', (2 * hr + 0.04, hr + 0.03, 0.3), (0, hr * 0.45, top - 0.18), m, A.head, 0.07)
    elif style == 'bowl':
        cap(-0.03, 0.62)
        box(f'{n}_hback', (2 * hr + 0.04, hr + 0.03, 0.3), (0, hr * 0.45, top - 0.16), m, A.head, 0.07)
        box(f'{n}_bangs', (2 * hr - 0.04, 0.1, 0.1), (0, -hr + 0.04, top - 0.07), m, A.head, 0.04)
    elif style == 'buzz':
        cap(-0.08, 0.42)
    elif style == 'messy':         # messy teen mop: low-volume top, thin strands to the brows
        rnd = random.Random(sum(map(ord, n)))
        cap(-0.055, 0.6)
        box(f'{n}_hback', (2 * hr + 0.05, hr + 0.04, 0.36), (0, hr * 0.45, top - 0.2), m, A.head, 0.08)
        for i in range(14):        # soft waves on top
            a = rnd.uniform(0, math.tau); r = rnd.uniform(0.05, 0.24)
            x, y = math.cos(a) * r, math.sin(a) * r * 0.9 + 0.03
            o = sphere(f'{n}_wave{i}', rnd.uniform(0.09, 0.115), (x, y, top + 0.02 + rnd.uniform(0, 0.04)), m, A.head,
                       scale=(1.5, 0.75, 0.6))
            o.rotation_euler = (0, 0, a)
        for i in range(10):        # thin strands that stop above the eyebrows
            x = -0.24 + i * 0.053 + rnd.uniform(-0.01, 0.01)
            o = sphere(f'{n}_fr{i}', 0.05, (x, -hr + 0.045, top - 0.06 - rnd.uniform(0, 0.02)), m, A.head,
                       scale=(0.62, 0.5, 1.65))
            o.rotation_euler = (math.radians(-12), rnd.uniform(-0.45, 0.45), 0)
        for s in (1, -1):
            sphere(f'{n}_lock{s}', 0.06, (s * (hr - 0.005), -0.06, top - 0.15), m, A.head, scale=(0.55, 0.8, 1.4))
    elif style == 'long':
        cap(-0.05, 0.6)
        box(f'{n}_hlong', (0.62, 0.16, 0.7), (0, 0.22, top - 0.42), m, A.head, 0.06)
        for s in (1, -1):
            box(f'{n}_hlside{s}', (0.12, 0.3, 0.55), (s * 0.27, 0.06, top - 0.34), m, A.head, 0.05)
    elif style == 'bun':
        cap(-0.05, 0.6); sphere(f'{n}_bun', 0.14, (0, 0.15, top + 0.1), m, A.head)
    elif style == 'pigtails':
        cap(-0.05, 0.6)
        for s in (1, -1):
            sphere(f'{n}_pig{s}', 0.12, (s * 0.33, 0.08, top - 0.12), m, A.head, scale=(1, 1, 1.5))
    elif style == 'curly':
        rnd = random.Random(sum(map(ord, n)))
        cap(-0.06, 0.7)
        for i in range(30):
            th = rnd.uniform(0, math.tau); ph = rnd.uniform(0, 1.3)
            x = math.cos(th) * math.sin(ph) * 0.3; y = math.sin(th) * math.sin(ph) * 0.3 + 0.03
            z = top - 0.06 + math.cos(ph) * 0.12
            if y < -0.2 and z < top - 0.1:
                continue
            sphere(f'{n}_cu{i}', rnd.uniform(0.07, 0.1), (x, y, z), m, A.head)


# ------------------------------------------------------------------ layers (clothing / props)
def hoodie(color, strings='#f2c230', pocket=True):
    def f(A):
        m = M(f'{A.name}_hood', color)
        box(f'{A.name}_hoodback', (0.62, 0.2, 0.36), (0, U / 2 + 0.04, 2 * U - 0.05), m, A.torso, 0.06)
        for s in (1, -1):
            box(f'{A.name}_string{s}', (0.03, 0.03, 0.26), (s * 0.08, -U / 2 - 0.012, 2 * U - 0.2), M('str' + strings, strings, 0.5), A.torso, 0.008)
        if pocket:
            box(f'{A.name}_pocket', (0.5, 0.03, 0.2), (0, -U / 2 - 0.012, 0.26), m, A.torso, 0.01)
    return f


def stripes(color, n=5):
    def f(A):
        m = M(f'{A.name}_stripe', color)
        for k in range(n):
            z = 0.12 + k * (2 * U - 0.2) / (n - 1)
            box(f'{A.name}_st{k}', (A.tw + 0.01, U + 0.01, 0.07), (0, 0, z), m, A.torso, 0.0)
            for arm in (A.arm_l, A.arm_r):
                if k < 2:
                    box(f'{A.name}_sst{k}{arm.name}', (U + 0.01, U + 0.01, 0.06), (0, 0, -0.05 - k * 0.14), m, arm, 0.0)
    return f


def overalls(color):
    def f(A):
        m = M(f'{A.name}_ovr', color)
        box(f'{A.name}_bib', (0.46, 0.03, 0.38), (0, -U / 2 - 0.01, 0.55), m, A.torso, 0.01)
        box(f'{A.name}_ovrbelt', (A.tw + 0.01, U + 0.01, 0.2), (0, 0, 0.1), m, A.torso, 0.0)
        for s in (1, -1):
            box(f'{A.name}_strap{s}', (0.08, U + 0.02, 0.06), (s * 0.2, 0, 2 * U - 0.03), m, A.torso, 0.0)
            box(f'{A.name}_strapf{s}', (0.08, 0.03, 0.2), (s * 0.2, -U / 2 - 0.01, 2 * U - 0.13), m, A.torso, 0.0)
            sphere(f'{A.name}_btn{s}', 0.025, (s * 0.2, -U / 2 - 0.03, 0.72), M('btny', '#f2c230', 0.4), A.torso)
    return f


def beanie(color, letter=None):
    def f(A):
        m = M(f'{A.name}_beanie', color)
        sphere(f'{A.name}_bdome', A.hr + 0.04, (0, 0.0, A.top - 0.05), m, A.head, scale=(1, 1, 0.78))
        cylinder(f'{A.name}_bcuff', A.hr + 0.045, 0.12, (0, 0, A.top - 0.12), m, A.head, verts=40, bevel=0.03)
    return f


def cap(color, brim=None, backwards=False):
    def f(A):
        m = M(f'{A.name}_cap', color, 0.5); mb = M(f'{A.name}_brim', brim or color, 0.5)
        sphere(f'{A.name}_capdome', A.hr + 0.03, (0, 0.01, A.top - 0.06), m, A.head, scale=(1, 1, 0.62))
        y = (A.hr + 0.08) * (1 if backwards else -1)
        b = cylinder(f'{A.name}_capbrim', 0.2, 0.03, (0, y, A.top - 0.09), mb, A.head, verts=32, bevel=0.01, rot=(0, 0, 0))
        b.scale = (1.0, 0.75, 1.0)
    return f


def headphones(color='#f4f4f6', pad='#2a2a30'):
    def f(A):
        m = gloss(f'{A.name}_hp', hexcol(color), 0.3, 0.3)
        torus(f'{A.name}_hpband', A.hr + 0.05, 0.03, (0, 0.03, A.top - 0.24), (90, 0, 0), m, A.head)
        for s in (1, -1):
            cylinder(f'{A.name}_hpcup{s}', 0.11, 0.1, (s * (A.hr + 0.05), 0.03, 0.27), m, A.head, verts=32, bevel=0.03, rot=(0, 90, 0))
            cylinder(f'{A.name}_hppad{s}', 0.09, 0.04, (s * (A.hr + 0.005), 0.03, 0.27), M('hppad', pad, 0.7), A.head, verts=32, bevel=0.01, rot=(0, 90, 0))
    return f


def shirt_text(lines, x=-0.36, z0=0.72, size=0.15, step=0.155, font='impact.ttf'):
    """printed words on the shirt front: lines = [(text, color), ...]"""
    def f(A):
        cu_font = load_font(font)
        for i, (t, col) in enumerate(lines):
            cu = bpy.data.curves.new(f'{A.name}_txt{i}', 'FONT'); cu.body = t; cu.size = size
            cu.align_x = 'LEFT'; cu.align_y = 'CENTER'; cu.extrude = 0.003; cu.font = cu_font
            o = bpy.data.objects.new(f'{A.name}_txt{i}', cu); bpy.context.collection.objects.link(o)
            o.data.materials.append(M('txt' + col, col, 0.55))
            o.parent = A.torso; o.location = (x, -U / 2 - 0.006, z0 - i * step); o.rotation_euler = (math.radians(90), 0, 0)
    return f


def decal(name, img_path, size, loc, parent, rough=0.6):
    """flat image sticker (alpha) on a surface facing -Y"""
    me = bpy.data.meshes.new(name); w, h = size
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.parent = parent; o.location = loc
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; m.surface_render_method = 'DITHERED'
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = rough
    me.materials.append(m)
    return o


# ------------------------------------------------------------------ Hello Kitty style prints (user's own outfit)
def _srgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def _kitty(img, xx, yy, cx, cy, s, size):
    """white cat head with black outline, oval eyes, yellow nose, red bow on its right ear, whiskers"""
    def paint(mask, col, a=1.0):
        img[..., :3] = img[..., :3] * (1 - mask[..., None]) + _srgb(col) * mask[..., None]
        img[..., 3] = np.maximum(img[..., 3], mask * a)
    def ell(x, y, rx, ry, rot=0.0):
        dx, dy = xx - x, yy - y; c, sn = math.cos(rot), math.sin(rot)
        u, v = dx * c + dy * sn, -dx * sn + dy * c
        return np.clip((1 - np.sqrt((u / rx) ** 2 + (v / ry) ** 2)) * min(rx, ry) * size / 1.2, 0, 1)
    def capsule(ax, ay, bx, by, r):
        px, py, dx, dy = xx - ax, yy - ay, bx - ax, by - ay
        h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
        return np.clip((r - np.hypot(px - dx * h, py - dy * h)) * size / 1.2, 0, 1)
    ink = '#1b1b1f'
    for ex in (-1, 1):  # ears (outline then fill)
        paint(ell(cx + ex * 0.62 * s, cy - 0.5 * s, 0.3 * s, 0.3 * s), ink)
        paint(ell(cx + ex * 0.62 * s, cy - 0.5 * s, 0.25 * s, 0.25 * s), '#ffffff')
    paint(ell(cx, cy, 1.0 * s, 0.78 * s), ink)
    paint(ell(cx, cy, 0.94 * s, 0.72 * s), '#ffffff')
    for ex in (-1, 1):
        paint(ell(cx + ex * 0.36 * s, cy + 0.02 * s, 0.075 * s, 0.11 * s), ink)
        for k in (-1, 0, 1):    # whiskers
            paint(capsule(cx + ex * 0.7 * s, cy + (0.15 + k * 0.12) * s, cx + ex * 1.12 * s, cy + (0.12 + k * 0.17) * s, 0.018 * s), ink)
    paint(ell(cx, cy + 0.16 * s, 0.1 * s, 0.07 * s), ink)
    paint(ell(cx, cy + 0.16 * s, 0.085 * s, 0.055 * s), '#ffd23a')
    bx, by = cx + 0.62 * s, cy - 0.62 * s   # bow on her right ear (viewer's right)
    for e in (-1, 1):
        paint(ell(bx + e * 0.2 * s, by, 0.2 * s, 0.15 * s, e * 0.4), ink)
        paint(ell(bx + e * 0.2 * s, by, 0.165 * s, 0.12 * s, e * 0.4), '#e8282e')
    paint(ell(bx, by, 0.09 * s, 0.09 * s), ink); paint(ell(bx, by, 0.065 * s, 0.065 * s), '#e8282e')


def _paw(img, xx, yy, cx, cy, s, size, col='#ffffff'):
    def disc(x, y, r):
        return np.clip((r - np.hypot(xx - x, yy - y)) * size / 1.2, 0, 1)
    m = disc(cx, cy + 0.1 * s, 0.32 * s)
    for dx, dy in ((-0.34, -0.25), (-0.12, -0.42), (0.12, -0.42), (0.34, -0.25)):
        m = np.maximum(m, disc(cx + dx * s, cy + dy * s, 0.13 * s))
    img[..., :3] = img[..., :3] * (1 - m[..., None]) + _srgb(col) * m[..., None]


def kitty_pajama_tex(path=os.path.join(TEX, 'pj_kitty.png'), base='#f4a7c6', size=768):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    img = np.ones((size, size, 4), np.float32); img[..., :3] = _srgb(base)
    for cx, cy in ((0.27, 0.3), (0.77, 0.8)):
        _kitty(img, xx, yy, cx, cy, 0.14, size)
    for cx, cy in ((0.76, 0.28), (0.25, 0.8)):
        _paw(img, xx, yy, cx, cy, 0.12, size)
    img[..., 3] = 1.0
    _save_png(path, img)
    return path


def kitty_patch_tex(path=os.path.join(TEX, 'kitty_patch.png'), size=512):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    img = np.zeros((size, size, 4), np.float32)
    _kitty(img, xx, yy, 0.5, 0.55, 0.36, size)
    _save_png(path, img)
    return path


def _save_png(path, rgba):
    H, W = rgba.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), W, H, alpha=True)
    img.pixels.foreach_set(np.flipud(rgba).astype(np.float32).ravel())
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()


def print_mat(name, path, scale=2.2, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale,) * 3
    L(tc.outputs['Object'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    t.projection = 'BOX'; t.projection_blend = 0.15
    L(mp.outputs['Vector'], t.inputs['Vector']); L(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m


# ------------------------------------------------------------------ the channel hero
def son(name='son', loc=(0, 0, 0), rot_z=0.0, face='bored'):
    pj = print_mat('pj_kitty', kitty_pajama_tex(), scale=1.15)
    patch = kitty_patch_tex()
    def kitty_on_chest(A):
        decal(f'{A.name}_kittypatch', patch, (0.3, 0.3), (0.22, -U / 2 - 0.008, 0.52), A.torso)
    A = classic(name, skin='#e8b48e', shirt='#141418', pants='#f4a7c6', shoes='#f4a7c6', sole='#ffffff',
                sleeves='short', hair='#141416', hair_style='messy', scale=1.08, loc=loc, rot_z=rot_z,
                pants_mat=pj, face=face,
                layers=(headphones(),
                        shirt_text([('REAL', '#ffffff'), ('MEN', '#ff8cc0'), ('WEAR', '#ffffff'), ('HELLO KITTY', '#ff8cc0')],
                                   x=-0.36, z0=0.7, size=0.135, step=0.15),
                        kitty_on_chest))
    return A


# ------------------------------------------------------------------ role outfits (layered pieces)
F = lambda A: -U / 2 - 0.01          # shirt front surface (y)


def pom_beanie(color, pom='#ffffff'):
    def f(A):
        beanie(color)(A)
        sphere(f'{A.name}_pom', 0.09, (0, 0, A.top + 0.17), M(f'{A.name}_pom', pom, 0.8), A.head)
    return f


def headband(color):
    def f(A):
        cylinder(f'{A.name}_hband', A.hr + 0.022, 0.06, (0, 0, A.top - 0.09), M(f'{A.name}_hb', color, 0.5), A.head, verts=40, bevel=0.015)
    return f


def flat_cap(color):
    def f(A):
        m = M(f'{A.name}_flat', color, 0.7)
        sphere(f'{A.name}_flatdome', A.hr + 0.04, (0, 0.03, A.top - 0.03), m, A.head, scale=(1, 1.05, 0.42))
        b = cylinder(f'{A.name}_flatbrim', 0.2, 0.03, (0, -A.hr - 0.02, A.top - 0.06), m, A.head, verts=32, bevel=0.01)
        b.scale = (1.0, 0.6, 1.0)
    return f


def top_hat(color='#1c1c22', band='#d6362f'):
    def f(A):
        m = M(f'{A.name}_th', color, 0.45)
        cylinder(f'{A.name}_thbrim', A.hr + 0.12, 0.04, (0, 0, A.top + 0.0), m, A.head, verts=40, bevel=0.012)
        cylinder(f'{A.name}_thcrown', A.hr - 0.02, 0.42, (0, 0, A.top + 0.22), m, A.head, verts=40, bevel=0.02)
        cylinder(f'{A.name}_thband', A.hr - 0.015, 0.07, (0, 0, A.top + 0.06), M(f'{A.name}_thb', band, 0.5), A.head, verts=40, bevel=0.01)
    return f


def police_cap(color='#22336b', badge='#f2c230'):
    def f(A):
        m = M(f'{A.name}_pc', color, 0.45)
        cylinder(f'{A.name}_pctop', A.hr + 0.08, 0.1, (0, 0.02, A.top + 0.07), m, A.head, verts=40, bevel=0.03)
        cylinder(f'{A.name}_pcband', A.hr + 0.02, 0.12, (0, 0, A.top - 0.02), M('pcband', '#16161b', 0.5), A.head, verts=40, bevel=0.015)
        b = cylinder(f'{A.name}_pcvisor', 0.2, 0.025, (0, -A.hr - 0.04, A.top - 0.06), M('visor', '#0e0e12', 0.2), A.head, verts=32, bevel=0.008)
        b.scale = (1, 0.6, 1)
        cylinder(f'{A.name}_pcbadge', 0.05, 0.02, (0, -A.hr - 0.075, A.top + 0.04), M('gold', badge, 0.3, metal=0.8), A.head, verts=6, bevel=0.004, rot=(90, 0, 0))
    return f


def chef_hat(A):
    m = M('chefw', '#ffffff', 0.7)
    cylinder(f'{A.name}_chefband', A.hr + 0.02, 0.14, (0, 0, A.top - 0.02), m, A.head, verts=40, bevel=0.02)
    for k, (x, y) in enumerate(((0, 0), (0.13, 0.05), (-0.13, 0.05), (0.06, -0.1), (-0.06, -0.1))):
        sphere(f'{A.name}_puff{k}', 0.17, (x, y, A.top + 0.18), m, A.head)


def glasses(color='#2a2a30'):
    def f(A):
        m = M(f'{A.name}_gl', color, 0.35)
        for s in (1, -1):
            torus(f'{A.name}_rim{s}', 0.06, 0.012, (s * 0.1, -A.hr - 0.01, 0.3), (90, 0, 0), m, A.head, seg=24)
        box(f'{A.name}_bridge', (0.08, 0.02, 0.02), (0, -A.hr - 0.01, 0.31), m, A.head, 0.0)
    return f


def mustache(color='#5a3a22'):
    def f(A):
        m = M(f'{A.name}_st', color, 0.6)
        for s in (1, -1):
            box(f'{A.name}_st{s}', (0.13, 0.04, 0.05), (s * 0.065, -A.hr - 0.005, 0.2), m, A.head, 0.02, rot=(0, s * -14, 0))
    return f


def earrings(color='#f2c230'):
    def f(A):
        for s in (1, -1):
            sphere(f'{A.name}_ear{s}', 0.035, (s * (A.hr + 0.01), -0.02, 0.16), M('gold', color, 0.3, metal=0.8), A.head)
    return f


def cardigan(color, inner='#ffffff', buttons='#f2e6c8'):
    """open cardigan over a light top: inner panel + button row"""
    def f(A):
        box(f'{A.name}_inner', (0.26, 0.03, 2 * U - 0.1), (0, F(A), U + 0.02), M(f'{A.name}_inner', inner), A.torso, 0.005)
        for k in range(4):
            sphere(f'{A.name}_cb{k}', 0.025, (0.16, F(A) - 0.015, 0.18 + k * 0.17), M('cbtn', buttons, 0.4), A.torso)
        for s2 in (1, -1):
            box(f'{A.name}_cpk{s2}', (0.2, 0.03, 0.14), (s2 * 0.26, F(A), 0.2), M(f'{A.name}_cpk', color), A.torso, 0.01)
    return f


def sweater_vest(color, shirt='#ffffff'):
    def f(A):
        m = M(f'{A.name}_vest', color)
        box(f'{A.name}_vest', (A.tw + 0.015, U + 0.015, 2 * U - 0.22), (0, 0, U - 0.08), m, A.torso, 0.02)
        box(f'{A.name}_collarw', (0.4, U + 0.02, 0.1), (0, 0, 2 * U - 0.05), M(f'{A.name}_shirtc', shirt), A.torso, 0.02)
        for k in range(3):
            sphere(f'{A.name}_vb{k}', 0.022, (0, F(A) - 0.012, 0.2 + k * 0.16), M('vbtn', '#3a2414', 0.4), A.torso)
    return f


def suit(tie='#d6362f', shirt='#ffffff'):
    def f(A):
        box(f'{A.name}_shirtv', (0.26, 0.03, 0.55), (0, F(A), 2 * U - 0.3), M(f'{A.name}_sv', shirt), A.torso, 0.005)
        box(f'{A.name}_tie', (0.08, 0.035, 0.45), (0, F(A) - 0.01, 2 * U - 0.3), M(f'{A.name}_tie', tie, 0.4), A.torso, 0.01)
        for k in range(2):
            sphere(f'{A.name}_sb{k}', 0.025, (0.0, F(A) - 0.012, 0.15 + k * 0.14), M('sbtn', '#1d1f27', 0.4), A.torso)
    return f


def uniform(accent='#2b3f80', badge='#f2c230'):
    def f(A):
        ma = M(f'{A.name}_acc', accent)
        for s2 in (1, -1):
            box(f'{A.name}_upk{s2}', (0.22, 0.03, 0.17), (s2 * 0.22, F(A), 0.62), ma, A.torso, 0.01)
            box(f'{A.name}_col{s2}', (0.2, 0.04, 0.1), (s2 * 0.1, F(A) - 0.01, 2 * U - 0.04), ma, A.torso, 0.01, rot=(0, 0, s2 * -18))
        box(f'{A.name}_ubelt', (A.tw + 0.01, U + 0.01, 0.08), (0, 0, 0.04), M('ubelt', '#16161b', 0.4), A.torso, 0.0)
        if badge:
            cylinder(f'{A.name}_badge', 0.06, 0.02, (0.22, F(A) - 0.02, 0.76), M('gold', badge, 0.3, metal=0.8), A.torso, verts=6, bevel=0.004, rot=(90, 0, 0))
    return f


def apron(color='#2f9a5a'):
    def f(A):
        m = M(f'{A.name}_apron', color)
        box(f'{A.name}_apron', (0.6, 0.03, 0.9), (0, F(A) - 0.005, U - 0.05), m, A.torso, 0.01)
        box(f'{A.name}_apk', (0.32, 0.035, 0.14), (0, F(A) - 0.02, 0.3), M('apk', '#ffffff'), A.torso, 0.01)
        for s2 in (1, -1):
            box(f'{A.name}_astrap{s2}', (0.06, U + 0.02, 0.05), (s2 * 0.22, 0, 2 * U - 0.03), m, A.torso, 0.0)
    return f


def lab_coat(inner='#5aa0e8'):
    def f(A):
        m = M(f'{A.name}_coat', '#ffffff')
        box(f'{A.name}_coatinner', (0.22, 0.03, 2 * U - 0.1), (0, F(A), U + 0.02), M(f'{A.name}_ci', inner), A.torso, 0.005)
        for s2 in (1, -1):   # coat tails over the thighs
            box(f'{A.name}_tail{s2}', (0.4, U + 0.02, 0.3), (s2 * 0.21, 0, -0.14), m, A.torso, 0.02)
        torus(f'{A.name}_steth', 0.16, 0.015, (0, F(A) - 0.01, 2 * U - 0.2), (90, 0, 0), M('steth', '#2a2a30', 0.3), A.torso, seg=24)
        sphere(f'{A.name}_stethend', 0.04, (0.12, F(A) - 0.02, 0.48), M('stethm', '#c9ccd2', 0.2, metal=0.9), A.torso)
    return f


def chef_coat(A):
    for k in range(3):
        for s2 in (1, -1):
            sphere(f'{A.name}_ccb{k}{s2}', 0.025, (s2 * 0.12, F(A) - 0.01, 0.25 + k * 0.17), M('ccb', '#2a2a30', 0.4), A.torso)
    box(f'{A.name}_scarf', (0.36, U + 0.03, 0.09), (0, 0, 2 * U - 0.03), M('scarf', '#d6362f'), A.torso, 0.02)


def satchel(color='#7a4a24'):
    def f(A):
        m = M(f'{A.name}_bag', color)
        box(f'{A.name}_bag', (0.16, 0.42, 0.36), (-A.tw / 2 - 0.08, 0, 0.18), m, A.torso, 0.04)
        box(f'{A.name}_bagstrap', (0.07, 0.03, 1.1), (0, F(A) - 0.01, 0.48), m, A.torso, 0.0, rot=(0, -38, 0))
    return f


def hold_box(color='#c99a5a'):
    def f(A):
        box(f'{A.name}_box', (0.75, 0.55, 0.45), (0, -0.45, 0.45), M(f'{A.name}_cbox', color, 0.8), A.torso, 0.03)
        box(f'{A.name}_tape', (0.76, 0.12, 0.455), (0, -0.45, 0.45), M('tape', '#a8763a', 0.5), A.torso, 0.0)
    return f


def cane(A):
    m = M('cane', '#6b4226', 0.5)
    cylinder(f'{A.name}_cane', 0.025, 0.9, (0, -0.12, -0.75), m, A.arm_r, verts=12, bevel=0)
    torus(f'{A.name}_canehook', 0.06, 0.025, (0.06, -0.12, -0.3), (90, 0, 0), m, A.arm_r, seg=16)


def bow(color='#ff6fae'):
    def f(A):
        m = M(f'{A.name}_bow', color, 0.5)
        for s2 in (1, -1):
            sphere(f'{A.name}_bow{s2}', 0.08, (0.16 + s2 * 0.07, -0.05, A.top + 0.02), m, A.head, scale=(1.2, 0.6, 0.9))
        sphere(f'{A.name}_bowc', 0.04, (0.16, -0.05, A.top + 0.02), m, A.head)
    return f


def backpack(color):
    def f(A):
        box(f'{A.name}_pack', (0.6, 0.24, 0.62), (0, U / 2 + 0.12, 0.45), M(f'{A.name}_pack', color), A.torso, 0.06)
        for s2 in (1, -1):
            box(f'{A.name}_pstrap{s2}', (0.07, U + 0.03, 0.07), (s2 * 0.2, 0, 2 * U - 0.03), M(f'{A.name}_pack', color), A.torso, 0.0)
    return f


# ------------------------------------------------------------------ meme props sized for the classic head
def shades(color='#111116'):
    def f(A):
        m = gloss(f'{A.name}_shades', hexcol(color), 0.12, 0.8)
        for s in (1, -1):
            box(f'{A.name}_lens{s}', (0.17, 0.03, 0.1), (s * 0.1, -A.hr - 0.01, 0.31), m, A.head, 0.02)
        box(f'{A.name}_sbridge', (0.08, 0.025, 0.025), (0, -A.hr - 0.01, 0.33), m, A.head, 0.0)
    return f


def shades_on_head(color='#111116'):
    def f(A):
        m = gloss(f'{A.name}_shh', hexcol(color), 0.12, 0.8)
        for s in (1, -1):
            box(f'{A.name}_shh{s}', (0.16, 0.1, 0.035), (s * 0.1, -0.12, A.top + 0.03), m, A.head, 0.015, rot=(-15, 0, 0))
    return f


def hood_up(color):
    def f(A):
        m = M(f'{A.name}_hoodup', color)
        sphere(f'{A.name}_hoodshell', A.hr + 0.07, (0, 0.06, A.top - 0.2), m, A.head, scale=(1.0, 0.95, 1.12))
        torus(f'{A.name}_hoodrim', A.hr + 0.02, 0.04, (0, -A.hr + 0.06, 0.3), (90, 0, 0), m, A.head, seg=32)
    return f


def gamer_headset(color='#2a2a30', glow='#ff3b6b'):
    def f(A):
        headphones(color, glow)(A)
        box(f'{A.name}_mic', (0.03, 0.26, 0.03), (A.hr + 0.04, -0.15, 0.2), M('mic', color, 0.3), A.head, 0.01, rot=(0, 0, -20))
        sphere(f'{A.name}_micend', 0.035, (A.hr - 0.02, -0.28, 0.2), M('micg', glow, 0.3, emit=1.5), A.head)
    return f


def gold_chain(text=None):
    def f(A):
        gold = gloss('goldc', hexcol('#f2c230'), 0.15, 0.6, metal=1.0)
        for k in range(10):
            u = k / 9
            for s in (1, -1):
                sphere(f'{A.name}_gc{s}{k}', 0.028, (s * (0.25 - u * 0.22), F(A) - 0.01, 2 * U - 0.04 - u * 0.28), gold, A.torso, scale=(1, 0.7, 1))
        cylinder(f'{A.name}_gcp', 0.07, 0.03, (0, F(A) - 0.02, 2 * U - 0.38), gold, A.torso, verts=24, bevel=0.008, rot=(90, 0, 0))
    return f


def aura_label(text='+1000 AURA', color='#b26bff'):
    def f(A):
        cu = bpy.data.curves.new(f'{A.name}_aura', 'FONT'); cu.body = text; cu.size = 0.2
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.02; cu.bevel_depth = 0.006
        cu.font = load_font('bold')
        o = bpy.data.objects.new(f'{A.name}_aura', cu); bpy.context.collection.objects.link(o)
        o.data.materials.append(mat('aura' + color, hexcol(color), 0.4, emit=1.5))
        o.parent = A.head; o.location = (0, 0, A.top + 0.4); o.rotation_euler = (math.radians(90), 0, 0)
    return f


def iced_coffee(A):
    cup = gloss('icup', hexcol('#f4efe6'), 0.2, 0.5, alpha=1.0)
    cylinder(f'{A.name}_ic', 0.11, 0.34, (0, -0.12, -0.66), M('coffee', '#a8743f', 0.3), A.arm_r, verts=24, bevel=0.01)
    cylinder(f'{A.name}_iclid', 0.12, 0.05, (0, -0.12, -0.47), M('iclid', '#ffffff', 0.3), A.arm_r, verts=24, bevel=0.01)
    cylinder(f'{A.name}_icstraw', 0.018, 0.22, (0.03, -0.12, -0.37), M('straw', '#2fa84f', 0.4), A.arm_r, verts=8, bevel=0)


def phone(arm='l'):
    def f(A):
        a = A.arm_l if arm == 'l' else A.arm_r
        box(f'{A.name}_phone', (0.18, 0.03, 0.32), (0, -0.24, -0.66), M('phonec', '#1b1b22', 0.2), a, 0.02)
        box(f'{A.name}_pscr', (0.15, 0.01, 0.28), (0, -0.258, -0.66), mat('pscr', hexcol('#8fd3ff'), 0.1, emit=1.5), a, 0.0)
    return f


def tablet(A):
    box(f'{A.name}_tab', (0.56, 0.04, 0.4), (0, -0.52, 0.5), M('tab', '#e9e9ef', 0.3), A.torso, 0.03)
    box(f'{A.name}_tabscr', (0.49, 0.01, 0.33), (0, -0.545, 0.5), mat('tabscr', hexcol('#ff7ad9'), 0.1, emit=2.0), A.torso, 0.0)


def controller(A):
    box(f'{A.name}_pad', (0.46, 0.16, 0.2), (0, -0.5, 0.42), M('pad', '#f4f4f6', 0.35), A.torso, 0.07)
    for s in (1, -1):
        sphere(f'{A.name}_pb{s}', 0.032, (s * 0.12, -0.585, 0.45), M('pb' + str(s), '#ff3b6b' if s > 0 else '#3b8bff', 0.3), A.torso)


def shaker(A):
    cylinder(f'{A.name}_shk', 0.1, 0.34, (0, -0.12, -0.64), M('shk', '#30343f', 0.35), A.arm_r, verts=24, bevel=0.02)
    cylinder(f'{A.name}_shkc', 0.105, 0.07, (0, -0.12, -0.44), M('shkc', '#e2533f', 0.35), A.arm_r, verts=24, bevel=0.02)


def sweatband(color='#e2533f'):
    def f(A):
        cylinder(f'{A.name}_sweat', A.hr + 0.02, 0.07, (0, 0, A.top - 0.12), M('sweat' + color, color, 0.7), A.head, verts=40, bevel=0.02)
    return f


def donut(A):
    torus(f'{A.name}_donut', 0.11, 0.055, (0, -0.2, -0.7), (90, 0, 0), M('dough', '#d9a25e', 0.6), A.arm_r, seg=24)
    torus(f'{A.name}_icing', 0.11, 0.045, (0, -0.215, -0.7), (90, 0, 0), M('icing', '#ff7ab8', 0.35), A.arm_r, seg=24)


def money(A):
    for k in range(3):
        box(f'{A.name}_cash{k}', (0.28, 0.13, 0.05), (0, -0.2, -0.7 + k * 0.055), M('cash', '#4fbf5a', 0.6), A.arm_l, 0.01)


def beard(color):
    """short beard: a band hugging the lower jaw (below the mouth) + slim mustache"""
    def f(A):
        m = M(f'{A.name}_beard', color, 0.8)
        hr = A.hr
        cylinder(f'{A.name}_beardband', hr + 0.014, 0.085, (0, 0.0, 0.045), m, A.head, verts=40, bevel=0.03)
        for s2 in (1, -1):   # sideburns up to the hair
            box(f'{A.name}_burn{s2}', (0.05, 0.12, 0.2), (s2 * (hr - 0.005), -0.02, 0.2), m, A.head, 0.02)
            box(f'{A.name}_mst{s2}', (0.085, 0.03, 0.028), (s2 * 0.045, -hr - 0.006, 0.172), m, A.head, 0.012, rot=(0, s2 * -10, 0))
    return f


def zip_jacket(color, accent='#ffffff'):
    """grown-up quarter-zip: collar band + zip line, no drawstrings"""
    def f(A):
        m = M(f'{A.name}_zj', color)
        box(f'{A.name}_zcollar', (0.5, U + 0.04, 0.1), (0, 0, 2 * U - 0.02), m, A.torso, 0.03)
        box(f'{A.name}_zline', (0.025, 0.02, 0.42), (0, F(A) - 0.005, 2 * U - 0.25), M('zipline', accent, 0.4), A.torso, 0.0)
        box(f'{A.name}_zpull', (0.035, 0.03, 0.06), (0, F(A) - 0.015, 2 * U - 0.07), M('zippull', '#c9ccd2', 0.25, metal=0.8), A.torso, 0.005)
    return f


# ------------------------------------------------------------------ Sketchfab hair-parts kit (CC BY 4.0) layered on our hair
KIT_PATH = os.environ.get('RSS_HAIR_KIT', os.path.join(SKILL_DIR, 'assets', 'models', 'front_hair_parts.glb'))   # optional (CC BY 4.0 Sketchfab kit); skipped if absent
_KIT = {}
KIT_IDS = {13: 'Front_parts3_', 14: 'Front_parts4_', 15: 'Front_parts7_', 16: 'Front_parts_Front', 17: 'Front_parts_merging',
           10: 'Front_parts14_28', 18: 'PM3D_Sphere3D2', 6: 'Front_parts14_14', 3: 'Front_parts14_02'}


def _kit_mesh(num):
    if not _KIT:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=KIT_PATH)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.type == 'MESH':
                bpy.context.view_layer.update()
                me = o.data.copy(); me.transform(o.matrix_world)          # bake transform
                bb = [v.co for v in me.vertices]
                ctr = sum(bb, Vector()) / len(bb)
                me.transform(__import__('mathutils').Matrix.Translation(-ctr))
                xs = [v.co.x for v in me.vertices]; _KIT[o.name] = (me, max(xs) - min(xs))
            bpy.data.objects.remove(o, do_unlink=True)
    key = KIT_IDS[num]
    for n, v in _KIT.items():
        if n.startswith(key):
            return v
    raise KeyError(num)


def kit_piece(A, num, width, loc, rot=(0, 0, 0), mirror=False, color='#4a2c1a', tag='', sz=1.0):
    if not os.path.exists(KIT_PATH):      # optional hair-parts kit not installed: plain hair cap only
        return None
    me, w = _kit_mesh(num)
    o = bpy.data.objects.new(f'{A.name}_kit{num}{tag}', me); bpy.context.collection.objects.link(o)
    o.parent = A.head; o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in rot])
    s = width / max(w, 1e-4); o.scale = (-s if mirror else s, s, s * sz)
    o.data = me.copy(); o.data.materials.clear(); o.data.materials.append(M(f'{A.name}_kithair{color}', color, 0.5))
    for p in o.data.polygons: p.use_smooth = True
    return o


def kit_fringe(color, sides=True, long=False):
    """anime-style bangs + side locks layered over our hair cap"""
    def f(A):
        hr, top = A.hr, A.top
        kit_piece(A, 15, 0.54, (0, -hr + 0.03, top - 0.06), color=color, tag='bang', sz=0.5)
        if sides:
            for s in (1, -1):
                kit_piece(A, 14, 0.2, (s * (hr - 0.01), -0.08, top - 0.24), mirror=(s < 0), color=color, tag=f's{s}')
        if long:
            for s in (1, -1):
                kit_piece(A, 16, 0.24, (s * (hr + 0.02), 0.06, top - 0.5), rot=(0, 0, s * 15), mirror=(s < 0), color=color, tag=f'l{s}')
    return f
