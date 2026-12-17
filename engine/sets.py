"""Ready-made sets + story props: wedding, cafe, meeting room, fountain plaza, shower, classroom, dining room, bedroom+hallway+little-sister room.
Each builder takes an X offset (keep sets 100+ m apart) and returns a dict of handles the film animates. Props: pie, splat, plate, goggles,
controller, cord, gift box, sticky note, warm glow, hearts, splash, drop_blob, pop_in, bulb_horn, chair, window, room walls with door gaps."""
import bpy, math, random
from mathutils import Vector
from rig import box, cylinder, sphere, mat, gloss, hexcol, empty, area_light, load_font
import town, town2

C = town.C
ARTEGRA, ARIAL, COMIC, SYMBOL = "title", "bold", "comic", "symbol"   # logical fonts, resolved by rig.font_path


def text(name, body, loc, size=0.3, color='#ffffff', rot=(90, 0, 0), font=ARIAL, parent=None, emit=0.0, extrude=0.01, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.font = load_font(font)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(name + '_m', hexcol(color), 0.5, emit=emit))
    o.parent = parent; o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    return o


def cone(name, r1, r2, h, loc, material, parent=None, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    bpy.context.collection.objects.link(o); o.parent = parent; o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]; o.data.materials.append(material); o.data.shade_smooth()
    return o


def torus(name, R, r, loc, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=12)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection: c.objects.unlink(o)
    bpy.context.collection.objects.link(o); o.parent = parent; o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]; o.data.materials.append(material); o.data.shade_smooth()
    return o


WATER = None


def water_mat():
    global WATER
    if WATER is None:
        WATER = mat('waterblob', hexcol('#5fc8ff'), 0.05, emit=0.25, alpha=0.75)
    return WATER


# ------------------------------------------------------------------ generic room (walls with optional door gaps)
def wall_x(name, x, y0, y1, h, m, gaps=()):
    """wall in the YZ plane at x, from y0..y1; gaps = [(ya, yb, top)]"""
    cuts = [y0] + [v for g in sorted(gaps) for v in (g[0], g[1])] + [y1]
    for i in range(0, len(cuts), 2):
        a, b = cuts[i], cuts[i + 1]
        if b - a > 0.01:
            box(f'{name}_{i}', (0.25, b - a, h), (x, (a + b) / 2, h / 2), m, bevel=0)
    for g in gaps:
        box(f'{name}_top{g[0]}', (0.25, g[1] - g[0], h - g[2]), (x, (g[0] + g[1]) / 2, (h + g[2]) / 2), m, bevel=0)


def wall_y(name, y, x0, x1, h, m, gaps=()):
    cuts = [x0] + [v for g in sorted(gaps) for v in (g[0], g[1])] + [x1]
    for i in range(0, len(cuts), 2):
        a, b = cuts[i], cuts[i + 1]
        if b - a > 0.01:
            box(f'{name}_{i}', (b - a, 0.25, h), ((a + b) / 2, y, h / 2), m, bevel=0)
    for g in gaps:
        box(f'{name}_top{g[0]}', (g[1] - g[0], 0.25, h - g[2]), ((g[0] + g[1]) / 2, y, (h + g[2]) / 2), m, bevel=0)


def floor_boards(name, x0, x1, y0, y1, col='#c99a5a', line='#a87d45', plank=0.5):
    box(name, (x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, -0.1 + 0.02), C(col, 0.55), bevel=0)
    for k in range(int((x1 - x0) / plank)):
        box(f'{name}_l{k}', (0.02, y1 - y0, 0.01), (x0 + k * plank, (y0 + y1) / 2, 0.025), C(line, 0.6), bevel=0)


def room(name, ox, w, d, h=4.0, wall='#f3ead8', floor='#c99a5a', ceil=True, front=True):
    mw = C(wall, 0.8)
    floor_boards(name + '_floor', ox - w / 2, ox + w / 2, -d / 2, d / 2, floor)
    wall_y(name + '_back', d / 2, ox - w / 2, ox + w / 2, h, mw)
    if front:
        wall_y(name + '_front', -d / 2, ox - w / 2, ox + w / 2, h, mw)
    for s in (1, -1):
        wall_x(name + f'_side{s}', ox + s * w / 2, -d / 2, d / 2, h, mw)
        box(f'{name}_base{s}', (0.06, d, 0.16), (ox + s * (w / 2 - 0.14), 0, 0.08), C('#ffffff', 0.5), bevel=0.01)
    box(f'{name}_baseb', (w, 0.06, 0.16), (ox, d / 2 - 0.14, 0.08), C('#ffffff', 0.5), bevel=0.01)
    if ceil:
        box(f'{name}_ceil', (w + 0.5, d + 0.5, 0.2), (ox, 0, h + 0.1), C('#efe8da', 0.9), bevel=0)
    return mw


def window(name, loc, size=(1.6, 1.4), axis='y', sky='#bfe6ff', emit=1.3):
    """bright window pane + white frame + cross bars, on a wall facing the room"""
    w, hh = size
    rot = (0, 0, 0) if axis == 'y' else (0, 0, 90)
    r = empty(name, loc); r.rotation_euler = [math.radians(a) for a in rot]
    box(name + '_glass', (w, 0.05, hh), (0, 0, 0), mat('winsky' + sky, hexcol(sky), 0.1, emit=emit), r, 0)
    for e in (1, -1):
        box(name + f'_v{e}', (0.12, 0.16, hh + 0.24), (e * (w / 2 + 0.06), 0, 0), C('#ffffff', 0.45), r, 0.02)
        box(name + f'_h{e}', (w + 0.24, 0.16, 0.12), (0, 0, e * (hh / 2 + 0.06)), C('#ffffff', 0.45), r, 0.02)
    box(name + '_cv', (0.06, 0.12, hh), (0, 0, 0), C('#ffffff', 0.45), r, 0)
    box(name + '_ch', (w, 0.12, 0.06), (0, 0, 0), C('#ffffff', 0.45), r, 0)
    return r


def chair(name, loc, rot_z=0, col='#ffffff'):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    m = C(col, 0.45)
    box(name + '_seat', (0.6, 0.6, 0.08), (0, 0, 0.46), m, r, 0.03)
    box(name + '_back', (0.6, 0.07, 0.6), (0, 0.27, 0.8), m, r, 0.03)
    for sx in (1, -1):
        for sy in (1, -1):
            box(name + f'_l{sx}{sy}', (0.05, 0.05, 0.46), (sx * 0.25, sy * 0.25, 0.23), m, r, 0.01)
    return r


# ------------------------------------------------------------------ props the story needs
def pie(name, loc=(0, 0, 0), parent=None, s=1.0):
    r = empty(name, loc, parent); r.scale = (s,) * 3
    cylinder(name + '_tin', 0.2, 0.06, (0, 0, 0.03), C('#c9c9cf', 0.3, metal=0.8), r, verts=32, bevel=0.01)
    cylinder(name + '_crust', 0.19, 0.06, (0, 0, 0.07), C('#d89a4e', 0.6), r, verts=32, bevel=0.02)
    for k in range(7):
        a = k / 7 * math.tau
        sphere(name + f'_cr{k}', 0.07, (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.12), C('#fffaf0', 0.35), r, scale=(1, 1, 0.8))
    sphere(name + '_top', 0.06, (0, 0, 0.17), C('#e2333a', 0.3), r)
    return r


def splat(name, loc, parent=None, s=1.0, rot=(90, 0, 0)):
    """cream splat decal: flat white blobs"""
    r = empty(name, loc, parent); r.scale = (s,) * 3; r.rotation_euler = [math.radians(a) for a in rot]
    rnd = random.Random(hash(name) & 0xfff)
    for k in range(9):
        a = rnd.uniform(0, math.tau); d = rnd.uniform(0, 0.16)
        sphere(name + f'_{k}', rnd.uniform(0.05, 0.1), (math.cos(a) * d, math.sin(a) * d, 0), C('#fffaf0', 0.35), r, scale=(1, 1, 0.35))
    return r


def plate(name, loc, parent=None, rot=(0, 0, 0)):
    r = empty(name, loc, parent); r.rotation_euler = [math.radians(a) for a in rot]
    cylinder(name + '_p', 0.26, 0.03, (0, 0, 0), C('#fbfaf6', 0.2, coat=1.0), r, verts=40, bevel=0.01)
    torus(name + '_rim', 0.24, 0.018, (0, 0, 0.012), C('#5f86d8', 0.3), r)
    return r


def goggles(name, A):
    """swim goggles on an actor's head (eyes at the face front)"""
    g = empty(name, (0, -A.hr - 0.02, A.hh * 0.62 if hasattr(A, 'hh') else 0.3), A.head)
    lens = gloss('goglens', hexcol('#36c6ff'), 0.05, 1.0, emit=0.3); band = C('#ff3b6b', 0.4)
    for s in (1, -1):
        torus(name + f'_r{s}', 0.085, 0.025, (s * 0.12, 0, 0), band, g, rot=(90, 0, 0))
        cylinder(name + f'_l{s}', 0.075, 0.02, (s * 0.12, 0.005, 0), lens, g, verts=24, rot=(90, 0, 0))
    box(name + '_band', (A.hr * 2 + 0.06, A.hr * 2 + 0.04, 0.05), (0, A.hr, 0), band, g, 0.02)
    return g


def controller_prop(name, loc=(0, 0, 0), parent=None, col='#f4f4f6', rot=(0, 0, 0), cord=None):
    r = empty(name, loc, parent); r.rotation_euler = [math.radians(a) for a in rot]
    m = gloss('pad' + col, hexcol(col), 0.3)
    box(name + '_body', (0.34, 0.14, 0.06), (0, 0, 0), m, r, 0.03)
    for s in (1, -1):
        box(name + f'_grip{s}', (0.1, 0.16, 0.08), (s * 0.15, 0.05, -0.01), m, r, 0.04, rot=(0, 0, s * 20))
    sphere(name + '_ba', 0.018, (0.08, -0.01, 0.035), C('#ff3b6b', 0.3), r)
    sphere(name + '_bb', 0.018, (0.11, 0.02, 0.035), C('#3b8bff', 0.3), r)
    box(name + '_dp', (0.06, 0.02, 0.02), (-0.09, 0.0, 0.035), C('#2a2a30', 0.4), r, 0.005)
    return r


def cord(name, p0, p1, sag=0.25, col='#1d1d22', n=12):
    """a cable from p0 to p1 sagging down (made of short cylinders)"""
    pts = []
    for i in range(n + 1):
        u = i / n
        p = Vector(p0).lerp(Vector(p1), u); p.z -= sag * 4 * u * (1 - u)
        pts.append(p)
    m = C(col, 0.5)
    for i in range(n):
        a, b = pts[i], pts[i + 1]; d = b - a; mid = (a + b) / 2
        o = cylinder(f'{name}_{i}', 0.012, d.length + 0.01, mid, m, verts=8, bevel=0)
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    plug = box(name + '_plug', (0.05, 0.08, 0.04), pts[-1], C('#2a2a30', 0.4), bevel=0.01)
    return plug


def gift_box(name, loc, parent=None, s=1.0, col='#ff5fa2'):
    r = empty(name, loc, parent); r.scale = (s,) * 3
    box(name + '_b', (0.36, 0.26, 0.2), (0, 0, 0.1), gloss('gift' + col, hexcol(col), 0.3), r, 0.02)
    box(name + '_rv', (0.06, 0.27, 0.21), (0, 0, 0.1), C('#ffd000', 0.35), r, 0.005)
    box(name + '_rh', (0.37, 0.06, 0.21), (0, 0, 0.1), C('#ffd000', 0.35), r, 0.005)
    for s_ in (1, -1):
        sphere(name + f'_bow{s_}', 0.05, (s_ * 0.05, 0, 0.22), C('#ffd000', 0.35), r, scale=(1.3, 0.6, 0.8))
    return r


def sticky_note(name, loc, rot=(90, 0, 0), parent=None, lines=('For Miks <3',), s=1.0):
    r = empty(name, loc, parent); r.rotation_euler = [math.radians(a) for a in rot]; r.scale = (s,) * 3
    box(name + '_paper', (0.5, 0.5, 0.008), (0, 0, 0), C('#fff27a', 0.7), r, 0.0)
    for i, ln in enumerate(lines):
        text(name + f'_t{i}', ln, (0, 0.13 - i * 0.12, 0.006), 0.075, '#e2335a' if i == 0 else '#2f62c9', rot=(0, 0, 0), font=COMIC, parent=r)
    return r


def warm_glow(name, A, color='#ffb347'):
    """soft emissive halo + point light around an actor; animate its scale (0 = off)"""
    g = empty(name, (0, 0, 1.1), A.root)
    sphere(name + '_halo', 1.0, (0, 0, 0), mat(name + 'm', hexcol(color), 0.5, emit=0.7, alpha=0.07), g, scale=(0.9, 0.6, 1.3))
    L = bpy.data.lights.new(name + '_L', 'POINT'); L.energy = 90; L.color = hexcol(color); L.shadow_soft_size = 0.6
    lo = bpy.data.objects.new(name + '_L', L); bpy.context.collection.objects.link(lo); lo.parent = g; lo.location = (0, -0.6, 0.2)
    return g


def hearts(name, center, f0, n=6, seed=0, color='#ff4f7a', size=0.18, rise=1.6, dur=50):
    """little 3D hearts that float up and fade"""
    rnd = random.Random(seed)
    for k in range(n):
        o = text(f'{name}_{k}', '\u2665', (0, 0, 0), size * rnd.uniform(0.7, 1.3), color, rot=(90, 0, 0), font=SYMBOL, emit=0.6, extrude=0.02)
        a = Vector(center) + Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.3)))
        st = f0 + rnd.randint(0, 14)
        for f, u in ((st - 1, -1), (st, 0), (st + dur // 2, 0.5), (st + dur, 1)):
            if u < 0:
                o.scale = (0, 0, 0); o.location = a; o.keyframe_insert('scale', frame=f); o.keyframe_insert('location', frame=f); continue
            o.location = a + Vector((math.sin(u * 6 + k) * 0.15, 0, u * rise)); o.keyframe_insert('location', frame=f)
            sc = 1.0 if u < 0.7 else 0.0
            o.scale = (sc,) * 3; o.keyframe_insert('scale', frame=f)


def splash(name, center, f0, n=22, speed=2.6, up=2.4, size=0.07, seed=0, dur=24, spread=1.0):
    """water droplet burst (ballistic, shrinking)"""
    rnd = random.Random(seed); g = 9.0
    for k in range(n):
        o = sphere(f'{name}_{k}', size * rnd.uniform(0.6, 1.4), center, water_mat())
        a = rnd.uniform(0, math.tau); v = Vector((math.cos(a) * speed * rnd.uniform(0.3, 1) * spread, math.sin(a) * speed * rnd.uniform(0.3, 1) * spread, up * rnd.uniform(0.5, 1.2)))
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0 - 1)
        for i in range(0, dur + 1, 2):
            t = i / 30.0
            o.location = Vector(center) + v * t + Vector((0, 0, -0.5 * g * t * t))
            o.keyframe_insert('location', frame=f0 + i)
            s = max(0.0, 1 - i / dur); o.scale = (s, s, s); o.keyframe_insert('scale', frame=f0 + i)


def drop_blob(name, start, end, f0, f1, r=0.5):
    """a big water blob that falls from start to end (stretching), then vanishes into a splash"""
    o = sphere(name, r, start, water_mat())
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f0 - 1)
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0)
        o.location = Vector(start).lerp(Vector(end), u * u); o.keyframe_insert('location', frame=f)
        o.scale = (1 - 0.2 * u, 1 - 0.2 * u, 1 + 0.6 * u); o.keyframe_insert('scale', frame=f)
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f1 + 1)
    splash(name + '_sp', end, f1 + 1, n=26, speed=3.0, up=2.0, size=0.08, seed=len(name))
    return o


def pop_in(o, f, s=1.0, hide_after=None):
    """object appears at f with a springy scale pop"""
    o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=f - 1)
    for i, k in enumerate((1.25, 0.92, 1.04, 1.0)):
        o.scale = (s * k,) * 3; o.keyframe_insert('scale', frame=f + 2 + i * 2)
    if hide_after:
        o.scale = (s,) * 3; o.keyframe_insert('scale', frame=hide_after)
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=hide_after + 3)


def bulb_horn(name, loc, rot_z=0):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    sphere(name + '_bulb', 0.13, (0.0, 0.25, 0), C('#e2333a', 0.4), r, scale=(1, 1.2, 1))
    cylinder(name + '_neck', 0.04, 0.3, (0, 0.03, 0), C('#e8b84a', 0.25, metal=1.0), r, verts=16, rot=(90, 0, 0))
    cone(name + '_bell', 0.04, 0.2, 0.32, (0, -0.25, 0), C('#e8b84a', 0.25, metal=1.0), r, rot=(90, 0, 0))
    return r


# ------------------------------------------------------------------ sets
def wedding(ox):
    """park wedding: aisle, white chairs, flower arch, bunting, trees + houses behind"""
    H = {}
    box('wed_lawn', (40, 40, 0.04), (ox, 0, 0.02), C('#6fd35a', 0.9), bevel=0)
    box('wed_aisle', (1.6, 12, 0.03), (ox, -2, 0.05), C('#fffaf0', 0.6), bevel=0)
    rnd = random.Random(3)
    for k in range(40):   # petals
        box(f'petal{k}', (0.08, 0.06, 0.01), (ox + rnd.uniform(-0.7, 0.7), rnd.uniform(-8, 3.5), 0.07), C(rnd.choice(['#ff8fb3', '#ffffff', '#ff5f8f']), 0.5), bevel=0, rot=(0, 0, rnd.uniform(0, 90)))
    for row in range(4):
        for s in (1, -1):
            for c in range(3):
                chair(f'wch{row}{s}{c}', (ox + s * (1.6 + c * 0.9), -1.5 - row * 1.5, 0), 180)
    # flower arch
    torus('wed_arch', 2.0, 0.12, (ox, 4.0, 0.2), C('#ffffff', 0.4), rot=(90, 0, 0))
    rnd = random.Random(5)
    for k in range(26):
        a = math.pi * k / 25
        town.gem(f'archfl{k}', 0.2, (ox + math.cos(a) * 2.0, 4.0 + rnd.uniform(-0.15, 0.15), 0.2 + math.sin(a) * 2.0),
                 rnd.choice(['#ff5f8f', '#ffffff', '#ffd000', '#ff8fb3']), None, rnd)
    box('wed_step', (4.6, 2.2, 0.2), (ox, 4.0, 0.1), C('#fffaf0', 0.6), bevel=0.03)
    flag_cols = ['#ffffff', '#ff8fb3']
    for i in range(18):
        x = ox - 9 + i
        box(f'wbunt{i}', (0.36, 0.02, 0.4), (x, 6.5, 4.6 - 0.6 * math.sin(math.pi * i / 17)), C(flag_cols[i % 2], 0.5), bevel=0, rot=(0, 45, 0))
    for k in range(6):
        town2.inst(f'wtree{k}', town2.tree_proto(k % 4), (ox - 14 + k * 5.6, 12 + (k % 2) * 3, 0), k * 50, 1.2)
        town2.inst(f'wbush{k}', town2.bush_proto(k % 4), (ox - 10 + k * 4, 7.5, 0), 0, 1.1)
    for k in range(7):
        town2.inst(f'whouse{k}', town2.house_proto(k), (ox - 33 + k * 11, 30, 0), 0)
    H['arch'] = (ox, 4.0)
    return H


def cafe(ox):
    H = {}
    box('cafe_walk', (30, 8, 0.15), (ox, -1, 0.075), C('#d8d2c6', 0.8), bevel=0)
    box('cafe_bld', (14, 7, 6.5), (ox, 6.5, 3.25), C('#f6e7b8', 0.7), bevel=0.05)
    box('cafe_trim', (14.3, 7.3, 0.4), (ox, 6.5, 6.6), C('#5a3a2a', 0.6), bevel=0.04)
    box('cafe_win', (8.0, 0.1, 2.6), (ox - 1.5, 2.95, 1.9), gloss('cafewin', hexcol('#ffd9a0'), 0.05, 1.0, emit=0.8), bevel=0)
    box('cafe_door', (1.6, 0.12, 2.8), (ox + 4.4, 2.95, 1.4), gloss('cafedoor', hexcol('#2f8a3a'), 0.3), bevel=0.03)
    for k in range(8):   # striped awning
        box(f'awn{k}', (1.0, 2.2, 0.08), (ox - 3.5 + k * 1.0, 1.9, 3.75), C('#e2533f' if k % 2 else '#ffffff', 0.5), bevel=0.01, rot=(-18, 0, 0))
    text('cafe_sign', 'CAFE', (ox - 1.5, 2.9, 5.0), 1.0, '#5a3a2a', font=ARTEGRA, extrude=0.08)
    for k, x in enumerate((-4.5, 1.5)):
        cylinder(f'ctab{k}', 0.55, 0.05, (ox + x, -1.2, 1.0), C('#ffffff', 0.4), verts=32)
        cylinder(f'ctabp{k}', 0.05, 1.0, (ox + x, -1.2, 0.5), C('#2e3440', 0.4, metal=0.6), verts=12)
        cylinder(f'cumb{k}', 0.04, 2.6, (ox + x, -1.2, 1.3), C('#2e3440', 0.4, metal=0.6), verts=12)
        cone(f'cumbt{k}', 1.5, 0.05, 0.5, (ox + x, -1.2, 2.7), C('#2f8a3a' if k else '#e2533f', 0.5), verts=12)
    for k in range(5):
        town2.inst(f'cplant{k}', town2.bush_proto(k % 4), (ox - 6 + k * 3, 2.6, 0.15), 0, 0.6)
    for k in range(4):
        town2.inst(f'chouse{k}', town2.house_proto(k + 2), (ox - 24 + k * 16 + (8 if k > 1 else 0), 9, 0), 0)
    town.lamp('clamp', (ox + 8, -4.5, 0.15))
    cup = empty('karen_cup', (0, 0, 0))
    cylinder('karen_cup_c', 0.07, 0.18, (0, 0, 0), C('#ffffff', 0.4), cup, verts=20)
    cylinder('karen_cup_l', 0.06, 0.02, (0, 0, 0.1), C('#d7a86e', 0.4), cup, verts=20)
    H['cup'] = cup
    return H


def meeting(ox):
    H = {}
    room('meet', ox, 10, 9, 3.8, wall='#e8edf2', floor='#9aa3ad')
    box('mtable', (5.2, 1.8, 0.1), (ox, 0.2, 0.9), gloss('mtab', hexcol('#6b4a2e'), 0.3), bevel=0.03)
    for sx in (-2.2, 2.2):
        box(f'mtl{sx}', (0.12, 1.4, 0.88), (ox + sx, 0.2, 0.44), C('#3b3f4c', 0.4), bevel=0.01)
    box('wboard', (3.6, 0.08, 2.0), (ox, 4.35, 2.0), C('#ffffff', 0.3), bevel=0.02)
    box('wboardf', (3.8, 0.06, 2.2), (ox, 4.4, 2.0), C('#9aa3ad', 0.3, metal=0.6), bevel=0.02)
    for k, h in enumerate((0.5, 0.8, 1.1, 1.4)):   # rising chart
        box(f'wbar{k}', (0.35, 0.03, h), (ox - 1.0 + k * 0.6, 4.3, 1.25 + h / 2), C(['#e2533f', '#f2b84b', '#2fae6a', '#2f62c9'][k], 0.4), bevel=0)
    text('wbtxt', 'Q3 GROWTH', (ox, 4.28, 2.8), 0.28, '#2a2a30', rot=(90, 0, 0))
    for k in range(3):
        window(f'mwin{k}', (ox - 4.88, -2.5 + k * 2.5, 2.1), (1.8, 1.6), axis='x', sky='#a9dcf7')
    for k, x in enumerate((-1.6, 0, 1.6)):
        for s in (1, -1):
            chair(f'mch{k}{s}', (ox + x, 0.2 + s * 1.3, 0), 180 if s < 0 else 0, '#3b3f4c')
    cylinder('mplant', 0.3, 0.6, (ox + 4.2, 3.8, 0.3), C('#e8e2d6', 0.6), verts=24)
    town2.inst('mplantb', town2.bush_proto(1), (ox + 4.2, 3.8, 0.5), 0, 0.6)
    text('mclock', '9:05', (ox + 2.6, 4.32, 3.2), 0.3, '#2a2a30', rot=(90, 0, 0))
    area_light((ox, 0, 3.6), (0, 0, 0), 6, 420, (1, 0.97, 0.9), 'meetL')
    return H


def fountain_plaza(ox):
    H = {}
    cylinder('plz', 14, 0.12, (ox, 0, 0.06), C('#d8cbb0', 0.8), verts=64, bevel=0.02)
    for k in range(1, 7):
        torus(f'plzring{k}', k * 2.0, 0.03, (ox, 0, 0.12), C('#b8a98a', 0.8))
    rim = C('#e8e2d6', 0.6)
    torus('f_rim', 2.4, 0.28, (ox, 0, 0.55), rim)
    cylinder('f_wall', 2.45, 0.6, (ox, 0, 0.3), rim, verts=64, bevel=0.03)
    H['water'] = cylinder('f_water', 2.2, 0.06, (ox, 0, 0.66), water_mat(), verts=64, bevel=0)
    cylinder('f_col', 0.3, 1.6, (ox, 0, 1.3), rim, verts=24)
    cylinder('f_bowl', 0.9, 0.18, (ox, 0, 2.1), rim, verts=40, bevel=0.06)
    cylinder('f_jet', 0.08, 0.9, (ox, 0, 2.6), water_mat(), verts=16, bevel=0)
    sphere('f_jettop', 0.2, (ox, 0, 3.05), water_mat(), scale=(1.4, 1.4, 0.6))
    for k in range(10):   # falling sheets from the bowl
        a = k / 10 * math.tau
        cylinder(f'f_fall{k}', 0.04, 1.3, (ox + math.cos(a) * 0.88, math.sin(a) * 0.88, 1.4), water_mat(), verts=8, bevel=0)
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        town2.bench(f'pbench{k}', (ox + math.cos(a) * 7.5, math.sin(a) * 7.5, 0.12), math.degrees(a) + 90)
        town2.inst(f'ptree{k}', town2.tree_proto(k), (ox + math.cos(a + 0.4) * 10.5, math.sin(a + 0.4) * 10.5, 0), k * 30, 1.1)
    # school behind
    box('pschool', (24, 8, 7), (ox, 20, 3.5), town.brick_mat() if hasattr(town, 'brick_mat') else C('#e2533f', 0.8), bevel=0.05)
    box('pschoolr', (25, 9, 0.6), (ox, 20, 7.2), C('#f4ecd6', 0.6), bevel=0.05)
    for k in range(8):
        for z in (2.0, 5.0):
            box(f'psw{k}{z}', (1.6, 0.12, 1.4), (ox - 9 + k * 2.6, 15.95, z), mat('cwin', hexcol('#bfe6ff'), 0.1, emit=1.2), bevel=0.02)
    box('psdoor', (2.6, 0.15, 3.0), (ox, 15.95, 1.5), C('#2f62c9', 0.4), bevel=0.03)
    text('pschooltxt', 'SCHOOL', (ox, 15.85, 6.0), 1.1, '#ffffff', extrude=0.08, font=ARTEGRA)
    cylinder('pflag', 0.06, 9, (ox + 13, 14, 4.5), C('#d8d8dc', 0.3, metal=0.8), verts=12)
    box('pflagc', (1.6, 0.03, 1.0), (ox + 13.85, 14, 8.4), C('#2f62c9', 0.5), bevel=0)
    for k in range(5):
        town2.inst(f'phouse{k}', town2.house_proto(k + 1), (ox - 40 + k * 20, 34, 0), 0)
    return H


def shower(ox):
    H = {}
    tile = C('#dff3fb', 0.25); tile2 = C('#7cc6de', 0.35)
    box('sh_floor', (6, 6, 0.2), (ox, 0, -0.08), C('#c8e6f0', 0.4), bevel=0)
    wall_y('sh_back', 1.6, ox - 3, ox + 3, 3.6, tile)
    wall_x('sh_l', ox - 1.6, -3, 1.6, 3.6, tile); wall_x('sh_r', ox + 1.6, -3, 1.6, 3.6, tile)
    for k in range(7):   # tile grout lines + accent row
        box(f'sh_g{k}', (3.2, 0.02, 0.02), (ox, 1.47, 0.4 + k * 0.45), C('#b8d8e4', 0.4), bevel=0)
    box('sh_acc', (3.2, 0.03, 0.22), (ox, 1.46, 1.6), tile2, bevel=0)
    box('sh_ceil', (6, 6, 0.2), (ox, 0, 3.7), C('#ffffff', 0.6), bevel=0)
    cylinder('sh_pipe', 0.04, 0.6, (ox, 1.2, 2.95), C('#d8d8dc', 0.2, metal=1.0), verts=12, rot=(90, 0, 0))
    cylinder('sh_head', 0.18, 0.08, (ox, 0.9, 2.9), C('#d8d8dc', 0.2, metal=1.0), verts=24, rot=(25, 0, 0))
    torus('sh_rail', 1.4, 0.03, (ox, 0, 3.2), C('#d8d8dc', 0.2, metal=1.0))
    for k in range(9):   # curtain folds (pulled to the left)
        box(f'sh_cur{k}', (0.16, 0.06, 2.6), (ox - 1.35 + (k % 2) * 0.05, -0.8 + k * 0.12, 1.9), C('#ffd000' if k % 2 else '#ff8fb3', 0.6), bevel=0.02)
    box('sh_soap', (0.18, 0.1, 0.06), (ox + 1.3, 1.3, 1.2), C('#ff8fb3', 0.3), bevel=0.02)
    box('sh_shelf', (0.6, 0.25, 0.05), (ox + 1.2, 1.4, 1.15), C('#ffffff', 0.3), bevel=0.01)
    for k in range(2):
        cylinder(f'sh_bottle{k}', 0.06, 0.25, (ox + 1.05 + k * 0.16, 1.4, 1.3), C(['#2fae6a', '#2f62c9'][k], 0.3), verts=16)
    area_light((ox, -1.2, 3.4), (0, 0, 0), 2.5, 160, (1, 0.98, 0.95), 'shL')
    # shower streams: thin falling droplets (animated by the film)
    H['head'] = (ox, 0.85, 2.82)
    return H


def classroom(ox):
    H = {}
    room('cls', ox, 12, 10, 4.2, wall='#e6d2ad', floor='#b9884c')
    box('board', (5.2, 0.12, 2.0), (ox, 4.8, 2.3), C('#2f5d4a', 0.85), bevel=0.02)
    box('boardframe', (5.4, 0.1, 2.2), (ox, 4.84, 2.3), C('#a87d45', 0.6), bevel=0.02)
    text('boardtxt', 'PIE CHARTS', (ox, 4.73, 2.6), 0.45, '#f4f4f0', rot=(90, 0, 0))
    cylinder('chartpie', 0.45, 0.02, (ox + 1.2, 4.73, 1.9), C('#f4f4f0', 0.9), verts=32, rot=(90, 0, 0))
    box('tdesk', (2.0, 0.9, 0.9), (ox + 2.6, 3.0, 0.45), C('#8a5a2b', 0.55), bevel=0.04)
    sphere('apple', 0.1, (ox + 2.2, 3.0, 0.98), C('#e2333a', 0.3))
    for r in range(2):
        for c in range(3):
            x, y = ox - 3 + c * 3, 0.2 - r * 2.4
            box(f'desk{r}{c}', (1.3, 0.8, 0.08), (x, y, 0.78), C('#e8c28a', 0.55), bevel=0.02)
            for sx in (-0.55, 0.55):
                box(f'dleg{r}{c}{sx}', (0.06, 0.06, 0.74), (x + sx, y, 0.37), C('#6b7280', 0.4), bevel=0)
    for k in range(3):
        window(f'cwin{k}', (ox - 5.88, -3 + k * 3, 2.3), (1.6, 1.6), axis='x')
    for k, col in enumerate(('#ff8fb3', '#7cc6de', '#ffd000', '#9ad17a')):   # posters
        box(f'cposter{k}', (0.05, 0.9, 1.2), (ox + 5.85, -3 + k * 2, 2.4), C(col, 0.6), bevel=0.01)
    text('cclock', '2:00', (ox - 2.8, 4.75, 3.6), 0.3, '#2a2a30', rot=(90, 0, 0))
    area_light((ox, 0, 4.0), (0, 0, 0), 8, 500, (1, 0.96, 0.88), 'clsLight')
    return H


def dining(ox):
    H = {}
    room('din', ox, 10, 9, 3.8, wall='#f2d6b3', floor='#a86f45')
    box('dtable', (2.6, 1.5, 0.1), (ox, 0.4, 0.92), C('#8a5a2b', 0.5), bevel=0.03)
    box('dcloth', (2.7, 1.6, 0.02), (ox, 0.4, 0.98), C('#ffffff', 0.7), bevel=0)
    for sx in (-1.2, 1.2):
        for sy in (-0.6, 0.6):
            box(f'dtl{sx}{sy}', (0.1, 0.1, 0.9), (ox + sx, 0.4 + sy, 0.45), C('#8a5a2b', 0.5), bevel=0.01)
    for k, (x, y) in enumerate(((-0.75, 0.4), (0.75, 0.4), (0, 0.85))):
        plate(f'dplate{k}', (ox + x, y, 1.0))
    cylinder('dpot', 0.25, 0.25, (ox + 0.1, 0.25, 1.12), C('#e2533f', 0.4), verts=32)
    window('dwin', (ox - 1.4, 4.38, 2.1), (2.0, 1.5), sky='#ffcf8a', emit=1.1)
    box('dcab', (3.0, 0.6, 2.2), (ox + 3.0, 4.1, 1.1), C('#ffffff', 0.4), bevel=0.03)
    for k in range(4):
        cylinder(f'dmug{k}', 0.06, 0.12, (ox + 2.0 + k * 0.4, 4.0, 2.28), C(['#e2533f', '#2f62c9', '#ffd000', '#2fae6a'][k], 0.4), verts=16)
    text('dclock', '2:00', (ox - 3.5, 4.36, 3.0), 0.3, '#2a2a30', rot=(90, 0, 0))
    L = bpy.data.lights.new('dLamp', 'POINT'); L.energy = 380; L.color = (1.0, 0.8, 0.55); L.shadow_soft_size = 0.4
    lo = bpy.data.objects.new('dLamp', L); bpy.context.collection.objects.link(lo); lo.location = (ox, 0.4, 3.1)
    cylinder('dshade', 0.4, 0.3, (ox, 0.4, 3.35), mat('dshadem', hexcol('#f2c230'), 0.4, emit=0.8), verts=24, bevel=0.02)
    area_light((ox, -2, 3.5), (0, 0, 0), 5, 220, (1, 0.95, 0.88), 'dinL')
    return H


def bedroom_hall(ox):
    """Miks's bedroom (x ox-5..ox+5, y -4.5..4.5) with its door in the right wall at y -3.2..-1.8, and the hallway
    (x ox+5..ox+19, y -4.5..-0.5) with Lily's door in its north wall at x ox+13.3..ox+14.7."""
    H = {}
    h = 3.8
    mw = C('#c9d9f0', 0.8); hw = C('#f3ead8', 0.8)
    floor_boards('bed_floor', ox - 5, ox + 5, -4.5, 4.5, '#b07a45')
    floor_boards('hall_floor', ox + 5, ox + 19, -4.5, -0.5, '#c99a5a')
    box('hall_runner', (12, 1.4, 0.02), (ox + 12, -2.5, 0.04), C('#b8402f', 0.7), bevel=0)
    wall_y('bed_back', 4.5, ox - 5, ox + 5, h, mw, gaps=[(ox - 3.4, ox - 1.4, 3.0)])     # window opening (filled below)
    box('bed_winsill', (2.0, 0.25, 1.1), (ox - 2.4, 4.5, 0.55), mw, bevel=0)
    wall_y('bed_front', -4.5, ox - 5, ox + 5, h, mw)
    wall_x('bed_left', ox - 5, -4.5, 4.5, h, mw)
    wall_x('bed_right', ox + 5, -4.5, 4.5, h, mw, gaps=[(-3.2, -1.8, 2.6)])
    wall_y('hall_n', -0.5, ox + 5, ox + 19, h, hw, gaps=[(ox + 13.3, ox + 14.7, 2.6)])
    wall_y('hall_s', -4.5, ox + 5, ox + 19, h, hw)
    wall_x('hall_end', ox + 19, -4.5, -0.5, h, hw)
    box('bed_ceil', (10.5, 9.5, 0.2), (ox, 0, h + 0.1), C('#efe8da', 0.9), bevel=0)
    box('hall_ceil', (14.5, 4.5, 0.2), (ox + 12, -2.5, h + 0.1), C('#efe8da', 0.9), bevel=0)
    # window with the real neighborhood behind it
    window('bed_win', (ox - 2.4, 4.5, 2.05), (1.75, 1.75), sky='#bfe6ff', emit=0.0)
    bpy.data.objects['bed_win_glass'].hide_render = True
    for k in range(4):
        town2.inst(f'bwh{k}', town2.house_proto((k * 3) % 8), (ox - 22 + k * 12, 26, 0), 180)
    for k in range(3):
        town2.inst(f'bwt{k}', town2.tree_proto(k), (ox - 8 + k * 7, 12, 0), k * 40, 1.1)
    # Miks's door (hinge at y=-3.2, panel toward -1.8; opens into the room: rotate +z)
    H['door'] = hinge = empty('miks_door_hinge', (ox + 5, -3.2, 0))
    box('miks_door', (0.08, 1.38, 2.55), (0, 0.69, 1.275), gloss('mdoor', hexcol('#ffffff'), 0.3), hinge, 0.02)
    sphere('miks_knob_i', 0.05, (-0.08, 1.2, 1.15), C('#d9b24a', 0.25, metal=1.0), hinge)
    sphere('miks_knob_o', 0.05, (0.08, 1.2, 1.15), C('#d9b24a', 0.25, metal=1.0), hinge)
    box('miks_sign', (0.03, 0.6, 0.3), (0.06, 0.69, 2.0), C('#1a1a20', 0.5), hinge, 0.01)
    text('miks_sign_t', 'KEEP OUT', (0.08, 0.69, 2.0), 0.1, '#ffd000', rot=(90, 0, 90), parent=hinge)
    for e in (-3.25, -1.75):
        box(f'mdf{e}', (0.3, 0.1, 2.7), (ox + 5, e, 1.35), C('#ffffff', 0.4), bevel=0.01)
    # Lily's door (hinge at x ox+13.3, opens into her room: rotate -z)
    H['ldoor'] = lh = empty('lily_door_hinge', (ox + 13.3, -0.5, 0))
    box('lily_door', (1.38, 0.08, 2.55), (0.69, 0, 1.275), gloss('ldoor', hexcol('#ffd1e6'), 0.3), lh, 0.02)
    sphere('lily_knob', 0.05, (1.2, -0.08, 1.15), C('#d9b24a', 0.25, metal=1.0), lh)
    box('lily_sign', (0.6, 0.03, 0.3), (0.69, -0.06, 2.0), C('#ffffff', 0.5), lh, 0.01)
    text('lily_sign_t', 'LILY', (0.69, -0.08, 2.0), 0.15, '#ff4f7a', font=COMIC, parent=lh)
    for k, dx in enumerate((-0.15, 0.15)):
        text(f'lily_heart{k}', '\u2665', (0.69 + dx * 3.2, -0.08, 2.0), 0.12, '#ff4f7a', font=SYMBOL, parent=lh)
    for e in (13.25, 14.75):
        box(f'ldf{e}', (0.1, 0.3, 2.7), (ox + e, -0.5, 1.35), C('#ffffff', 0.4), bevel=0.01)
    # Lily's room (x ox+11.5..ox+17, y -0.5..4.5): pink, bed, fairy lights, piggy bank
    lw = C('#ffc9de', 0.8)
    floor_boards('lily_floor', ox + 11.5, ox + 17, -0.5, 4.5, '#e8c9a8', '#d4b08c')
    wall_y('lily_n', 4.5, ox + 11.5, ox + 17, h, lw, gaps=[(ox + 13.4, ox + 15.0, 3.0)])
    box('lily_winsill', (1.6, 0.25, 1.1), (ox + 14.2, 4.5, 0.55), lw, bevel=0)
    window('lily_win', (ox + 14.2, 4.5, 2.05), (1.4, 1.75), sky='#ffd9a0', emit=0.0)
    bpy.data.objects['lily_win_glass'].hide_render = True
    wall_x('lily_w', ox + 11.5, -0.5, 4.5, h, lw); wall_x('lily_e', ox + 17, -0.5, 4.5, h, lw)
    box('lily_ceil', (5.8, 5.4, 0.2), (ox + 14.25, 2.0, h + 0.1), C('#fff4f8', 0.9), bevel=0)
    box('lbed_frame', (1.6, 2.6, 0.45), (ox + 16.0, 3.0, 0.22), C('#ffffff', 0.5), bevel=0.04)
    box('lbed_mat', (1.5, 2.4, 0.25), (ox + 16.0, 3.0, 0.55), C('#ff8fb3', 0.7), bevel=0.08)
    box('lbed_pillow', (1.0, 0.5, 0.2), (ox + 16.0, 3.95, 0.75), C('#ffffff', 0.6), bevel=0.07)
    box('lrug', (2.2, 2.2, 0.02), (ox + 13.6, 1.8, 0.03), C('#c9a0ff', 0.8), bevel=0)
    for k in range(14):
        sphere(f'lfairy{k}', 0.04, (ox + 11.7 + k * 0.38, 4.35, 3.2 - 0.25 * math.sin(math.pi * k / 13)), mat('fairy', hexcol('#fff1a8'), 0.2, emit=5.0))
    pig = empty('piggy', (ox + 12.4, 1.2, 0.0))
    sphere('piggy_b', 0.22, (0, 0, 0.22), gloss('pig', hexcol('#ff9ec4'), 0.3), pig, scale=(1.2, 1, 0.95))
    sphere('piggy_n', 0.08, (0, -0.25, 0.24), gloss('pig', hexcol('#ff9ec4'), 0.3), pig, scale=(1, 0.6, 0.8))
    for s_ in (1, -1):
        cone(f'piggy_e{s_}', 0.06, 0.0, 0.1, (s_ * 0.12, -0.08, 0.44), gloss('pig', hexcol('#ff9ec4'), 0.3), pig)
    H['piggy'] = pig
    box('ldresser', (1.2, 0.5, 0.9), (ox + 12.2, 4.1, 0.45), C('#ffffff', 0.4), bevel=0.03)
    for k in range(3):
        sphere(f'lplush{k}', 0.14, (ox + 11.9 + k * 0.3, 4.1, 1.05), C(['#ffd000', '#7cc6de', '#9ad17a'][k], 0.6))
    L2 = bpy.data.lights.new('lilyLamp', 'POINT'); L2.energy = 160; L2.color = (1.0, 0.8, 0.85); L2.shadow_soft_size = 0.5
    lo2 = bpy.data.objects.new('lilyLamp', L2); bpy.context.collection.objects.link(lo2); lo2.location = (ox + 14.2, 2.0, 3.3)
    # hallway dressing: photos, lamp, trash can (by Miks's door), plant
    for k, col in enumerate(('#ffd38a', '#a8dcf0', '#f7b6c8', '#c9f0b0')):
        box(f'hphoto{k}', (0.6, 0.05, 0.5), (ox + 7 + k * 2.6 + (1.5 if k > 1 else 0), -4.35, 2.0 + (k % 2) * 0.3), C('#5a3a2a', 0.5), bevel=0.01)
        box(f'hphotoi{k}', (0.48, 0.05, 0.38), (ox + 7 + k * 2.6 + (1.5 if k > 1 else 0), -4.33, 2.0 + (k % 2) * 0.3), C(col, 0.6), bevel=0)
    H['trash'] = (ox + 5.6, -0.95)
    tb = empty('trashcan', (ox + 5.6, -0.95, 0))
    cylinder('trash_b', 0.28, 0.6, (0, 0, 0.3), gloss('trashm', hexcol('#7cc6de'), 0.35), tb, verts=24, bevel=0.02)
    torus('trash_r', 0.28, 0.025, (0, 0, 0.6), C('#5aa6c0', 0.4), tb)
    for k in range(3):
        sphere(f'trash_paper{k}', 0.09, ((k - 1) * 0.1, 0.05 * k, 0.55), C('#ffffff', 0.7), tb, scale=(1, 1, 0.8))
    area_light((ox + 12, -2.5, h - 0.2), (0, 0, 0), 3, 190, (1, 0.9, 0.75), 'hallL')
    # ---- bedroom furniture
    box('bed_frame', (2.2, 3.2, 0.5), (ox - 3.6, 2.6, 0.25), C('#5a3a2a', 0.5), bevel=0.04)
    box('bed_mat', (2.0, 3.0, 0.3), (ox - 3.6, 2.6, 0.62), C('#ffffff', 0.7), bevel=0.08)
    box('bed_blanket', (2.05, 2.0, 0.12), (ox - 3.6, 2.0, 0.78), C('#2f62c9', 0.7), bevel=0.05)
    box('bed_pillow', (1.4, 0.6, 0.22), (ox - 3.6, 3.75, 0.86), C('#f4f4f6', 0.6), bevel=0.08)
    box('bed_head', (2.2, 0.15, 1.3), (ox - 3.6, 4.3, 0.65), C('#5a3a2a', 0.5), bevel=0.03)
    # TV wall (back right): stand, TV, console with plug socket
    box('tv_stand', (2.8, 0.7, 0.6), (ox + 2.0, 3.9, 0.3), C('#2a2a30', 0.4), bevel=0.03)
    box('tv', (2.6, 0.12, 1.5), (ox + 2.0, 4.1, 1.45), C('#141418', 0.3), bevel=0.03)
    H['screen'] = box('tv_screen', (2.4, 0.02, 1.32), (ox + 2.0, 4.03, 1.45), mat('screen_game', hexcol('#1b3a8a'), 0.2, emit=1.0), bevel=0)
    box('console', (0.7, 0.4, 0.12), (ox + 1.2, 3.75, 0.66), C('#f4f4f6', 0.3), bevel=0.02)
    sphere('console_led', 0.02, (ox + 1.45, 3.54, 0.68), mat('led', hexcol('#36c6ff'), 0.2, emit=4.0))
    for k in range(2):
        box(f'port{k}', (0.08, 0.02, 0.04), (ox + 1.0 + k * 0.15, 3.54, 0.64), C('#1d1d22', 0.4), bevel=0)
    # game on screen: colored blocks (two racing cars)
    text('tv_game', 'P1  vs  P2', (ox + 2.0, 4.0, 1.95), 0.16, '#ffffff', rot=(90, 0, 0), emit=2.0, font=ARTEGRA)
    H['tv_p1'] = box('tv_car1', (0.36, 0.04, 0.2), (ox + 1.3, 3.97, 1.3), mat('tvc1', hexcol('#ff3b6b'), 0.2, emit=3.0), bevel=0)
    H['tv_p2'] = box('tv_car2', (0.36, 0.04, 0.2), (ox + 1.3, 3.97, 1.0), mat('tvc2', hexcol('#36c6ff'), 0.2, emit=3.0), bevel=0)
    box('tv_road', (2.3, 0.015, 0.7), (ox + 2.0, 4.02, 1.15), mat('tvroad', hexcol('#3b3f4c'), 0.3, emit=1.0), bevel=0)
    H['tv_win'] = text('tv_win', 'P2 WINS!', (ox + 2.0, 3.99, 1.45), 0.3, '#ffd000', rot=(90, 0, 0), emit=3.0, font=ARTEGRA)
    H['tv_win'].scale = (0, 0, 0)                      # hidden until the film pops it in (pop_in)
    # couch facing the TV
    cm = C('#e2533f', 0.7)
    box('couch_base', (2.8, 1.0, 0.45), (ox + 2.0, 0.6, 0.23), cm, bevel=0.08)
    box('couch_back', (2.8, 0.3, 0.9), (ox + 2.0, 0.15, 0.6), cm, bevel=0.1)
    for s in (1, -1):
        box(f'couch_arm{s}', (0.3, 1.0, 0.65), (ox + 2.0 + s * 1.4, 0.6, 0.33), cm, bevel=0.08)
    box('rug', (3.6, 2.6, 0.02), (ox + 2.0, 2.0, 0.03), C('#ffd000', 0.8), bevel=0)
    # desk with alarm clocks + monitor + goggles
    box('desk', (1.0, 2.0, 0.08), (ox - 4.4, -1.6, 0.85), C('#f4f4f6', 0.4), bevel=0.02)
    for sy in (-2.5, -0.7):
        box(f'deskleg{sy}', (0.9, 0.06, 0.85), (ox - 4.4, sy, 0.43), C('#f4f4f6', 0.4), bevel=0)
    for k in range(3):   # alarm clocks
        cl = empty(f'alarm{k}', (ox - 4.55, -2.3 + k * 0.5, 0.89))
        cylinder(f'alarm{k}_b', 0.12, 0.08, (0, 0, 0.13), C(['#e2333a', '#ffd000', '#2f62c9'][k], 0.3), cl, verts=24, rot=(0, 90, 0))
        cylinder(f'alarm{k}_f', 0.1, 0.01, (0.045, 0, 0.13), C('#ffffff', 0.4), cl, verts=24, rot=(0, 90, 0))
        for s in (1, -1):
            sphere(f'alarm{k}_bell{s}', 0.05, (0, s * 0.08, 0.25), C('#c9c9cf', 0.3, metal=0.8), cl)
    H['alarms'] = [bpy.data.objects[f'alarm{k}'] for k in range(3)]
    # karma calendar (left wall, faces +X)
    cal = empty('karma_cal', (ox - 4.86, 0.6, 2.2)); cal.rotation_euler[2] = math.radians(90)
    box('cal_board', (2.2, 0.04, 1.7), (0, 0, 0), C('#ffffff', 0.6), cal, 0.01)
    box('cal_head', (2.2, 0.05, 0.32), (0, -0.01, 0.69), C('#e2333a', 0.5), cal, 0.01)
    text('cal_title', 'KARMA CALENDAR', (0, -0.04, 0.69), 0.16, '#ffffff', rot=(90, 0, 0), parent=cal, font=ARTEGRA)
    for r_ in range(1, 5):
        box(f'cal_gl{r_}', (2.1, 0.045, 0.012), (0, -0.01, 0.52 - r_ * 0.3), C('#d0d0d8', 0.6), cal, 0)
    rows_a = ['MON 9:00  SPLASH', 'TUE 9:00  GOGGLES', 'WED 2:00  PIE', 'THU 2:00  PLATE']
    rows_b = ['MON 4PM  LILY', 'TUE 4PM  LILY', 'WED 4PM  LILY', 'THU 4PM  LILY', 'FRI 4PM  LILY']
    H['cal_a'] = [text(f'cal_a{i}', t, (-0.95, -0.05, 0.4 - i * 0.3), 0.13, '#2a2a30', rot=(90, 0, 0), parent=cal, font=COMIC, align='LEFT') for i, t in enumerate(rows_a)]
    H['cal_a_x'] = [text(f'cal_ax{i}', 'X', (0.85, -0.05, 0.4 - i * 0.3), 0.16, '#2fae6a', rot=(90, 0, 0), parent=cal, font=ARTEGRA) for i in range(4)]
    H['cal_b'] = [text(f'cal_b{i}', t, (-0.95, -0.05, 0.43 - i * 0.24), 0.13, '#ff4f7a', rot=(90, 0, 0), parent=cal, font=COMIC, align='LEFT') for i, t in enumerate(rows_b)]
    H['cal_b_h'] = [text(f'cal_bh{i}', '\u2665', (0.85, -0.05, 0.43 - i * 0.24), 0.14, '#ff4f7a', rot=(90, 0, 0), parent=cal, font=SYMBOL) for i in range(5)]
    H['cal'] = cal
    # wall clock above the TV (hands set to 4:00)
    clk = empty('wclock', (ox + 3.8, 4.38, 3.0)); clk.rotation_euler[0] = math.radians(90)
    cylinder('wclock_f', 0.32, 0.05, (0, 0, 0), C('#ffffff', 0.4), clk, verts=40)
    torus('wclock_r', 0.32, 0.03, (0, 0, 0.0), C('#2a2a30', 0.4), clk)
    box('wclock_h', (0.04, 0.17, 0.02), (0.065, 0.04, 0.035), C('#2a2a30', 0.4), clk, 0, rot=(0, 0, -120))
    box('wclock_m', (0.03, 0.25, 0.02), (0, 0.11, 0.04), C('#2a2a30', 0.4), clk, 0)
    # posters + shelf (cat lives here) + lamp
    for k, (col, word) in enumerate((('#1a1a20', 'GG'), ('#ffd000', 'NO\nKARMA'))):
        box(f'bposter{k}', (1.0, 0.05, 1.3), (ox - 0.6 + k * 1.5, 4.36, 2.3), C(col, 0.6), bevel=0.01)
        text(f'bposter_t{k}', word, (ox - 0.6 + k * 1.5, 4.32, 2.3), 0.26, '#ff3b6b' if k == 0 else '#1a1a20', rot=(90, 0, 0), font=ARTEGRA)
    box('shelf', (0.3, 1.6, 0.06), (ox - 4.8, -3.0, 2.0), C('#ffffff', 0.4), bevel=0.01)
    for k in range(3):
        box(f'book{k}', (0.24, 0.08, 0.3), (ox - 4.78, -3.6 + k * 0.1, 2.18), C(['#e2533f', '#2f62c9', '#2fae6a'][k], 0.5), bevel=0.01)
    L = bpy.data.lights.new('bedLamp', 'POINT'); L.energy = 260; L.color = (1.0, 0.85, 0.65); L.shadow_soft_size = 0.5
    lo = bpy.data.objects.new('bedLamp', L); bpy.context.collection.objects.link(lo); lo.location = (ox, 0, 3.4)
    H['bedlamp'] = L
    area_light((ox, -1.0, 3.6), (0, 0, 0), 6, 320, (1, 0.95, 0.88), 'bedL')
    return H
