"""Detailed neighborhood + props for the 'karma' film. Houses / trees / cars are built once as prototype collections
and placed as collection instances, so a street of 50+ houses stays cheap to build and render."""
import bpy, math, random
from mathutils import Vector
from rig import box, cylinder, sphere, mat, gloss, hexcol, empty
import town

C = town.C
_PROTOS = {}


def _proto(name, builder):
    """build `builder()` into its own collection (excluded from the view layer) and return the collection"""
    if name in _PROTOS:
        return _PROTOS[name]
    coll = bpy.data.collections.new('P_' + name)
    bpy.context.scene.collection.children.link(coll)
    vl = bpy.context.view_layer
    prev = vl.active_layer_collection
    vl.active_layer_collection = vl.layer_collection.children[coll.name]
    builder()
    vl.active_layer_collection = prev
    vl.layer_collection.children[coll.name].exclude = True
    _PROTOS[name] = coll
    return coll


def inst(name, proto, loc, rot_z=0.0, s=1.0):
    o = bpy.data.objects.new(name, None)
    o.instance_type = 'COLLECTION'; o.instance_collection = proto
    bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler[2] = math.radians(rot_z); o.scale = (s, s, s)
    return o


# ------------------------------------------------------------------ props
def car(name, color='#e2533f', parent_loc=(0, 0, 0)):
    """toy sedan, origin on the ground at its centre, nose toward +X"""
    root = empty(name, parent_loc)
    body = gloss('car' + color, hexcol(color), 0.18, 0.8)
    glass = gloss('carglass', hexcol('#27384a'), 0.05, 1.0)
    box(name + '_body', (4.2, 1.9, 0.8), (0, 0, 0.75), body, root, 0.22)
    box(name + '_cab', (2.3, 1.7, 0.75), (-0.25, 0, 1.45), body, root, 0.25)
    for s in (1, -1):
        box(name + f'_sw{s}', (2.0, 0.05, 0.55), (-0.25, s * 0.86, 1.47), glass, root, 0.08)
    box(name + '_ws', (0.05, 1.55, 0.6), (0.92, 0, 1.45), glass, root, 0.08, rot=(0, -28, 0))
    box(name + '_rw', (0.05, 1.55, 0.6), (-1.42, 0, 1.45), glass, root, 0.08, rot=(0, 28, 0))
    tire = C('#1b1b1f', 0.8); hub = C('#d8d8dc', 0.25, metal=1.0)
    for x in (1.35, -1.35):
        for s in (1, -1):
            cylinder(name + f'_t{x}{s}', 0.42, 0.32, (x, s * 0.88, 0.42), tire, root, verts=24, bevel=0.06, rot=(90, 0, 0))
            cylinder(name + f'_h{x}{s}', 0.2, 0.34, (x, s * 0.88, 0.42), hub, root, verts=16, bevel=0.02, rot=(90, 0, 0))
    for s in (1, -1):
        box(name + f'_hl{s}', (0.06, 0.38, 0.2), (2.1, s * 0.6, 0.85), mat('headl', hexcol('#fff6d8'), 0.2, emit=2.0), root, 0.04)
        box(name + f'_tl{s}', (0.06, 0.38, 0.18), (-2.1, s * 0.6, 0.85), mat('taill', hexcol('#ff2a2a'), 0.3, emit=1.5), root, 0.04)
    box(name + '_bumpf', (0.2, 1.95, 0.22), (2.12, 0, 0.5), C('#cfcfd4', 0.3, metal=0.8), root, 0.08)
    box(name + '_bumpb', (0.2, 1.95, 0.22), (-2.12, 0, 0.5), C('#cfcfd4', 0.3, metal=0.8), root, 0.08)
    return root


def mailbox(name, loc, rot_z=0, col='#2f62c9'):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    box(name + '_post', (0.14, 0.14, 1.0), (0, 0, 0.5), C('#7a4e2e', 0.8), r, 0.02)
    box(name + '_box', (0.34, 0.6, 0.34), (0, 0, 1.12), gloss('mb' + col, hexcol(col), 0.3), r, 0.12)
    box(name + '_flag', (0.04, 0.08, 0.3), (0.19, 0.1, 1.25), C('#e2333a', 0.4), r, 0.01)
    return r


def hydrant(name, loc):
    r = empty(name, loc); red = gloss('hyd', hexcol('#e2333a'), 0.3)
    cylinder(name + '_b', 0.16, 0.6, (0, 0, 0.3), red, r, verts=16)
    sphere(name + '_t', 0.16, (0, 0, 0.62), red, r)
    cylinder(name + '_n', 0.07, 0.42, (0, 0, 0.38), red, r, verts=12, rot=(90, 0, 0))
    return r


def trash_bin(name, loc, col='#2f8a3a', s=1.0):
    r = empty(name, loc); r.scale = (s,) * 3
    box(name + '_b', (0.6, 0.7, 1.0), (0, 0, 0.5), gloss('bin' + col, hexcol(col), 0.4), r, 0.06)
    box(name + '_l', (0.66, 0.76, 0.1), (0, 0.02, 1.04), gloss('binl' + col, hexcol(col), 0.35), r, 0.04)
    return r


def bush(name, loc, s=1.0, rnd=None, col=None):
    rnd = rnd or random.Random(hash(name) & 0xffff)
    r = empty(name, loc); r.scale = (s,) * 3
    for i in range(3):
        z = rnd.uniform(0.5, 0.75)
        box(name + f'_{i}', (rnd.uniform(0.9, 1.3),) * 2 + (z * 1.6,), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.3, 0.3), z * 0.8),
            C(col or rnd.choice(['#3f9c3a', '#4fb043', '#2f8a3a']), 0.75), r, 0.3, rot=(0, 0, rnd.uniform(0, 90)))
    return r


def picket(name, x0, x1, y, h=0.85, col='#ffffff', gap=None):
    m = C(col, 0.55); n = int((x1 - x0) / 0.42)
    for i in range(n + 1):
        x = x0 + i * 0.42
        if gap and gap[0] < x < gap[1]:
            continue
        box(f'{name}_p{i}', (0.14, 0.08, h), (x, y, h / 2), m, bevel=0.03)
    for z in (h * 0.3, h * 0.72):
        if gap:
            box(f'{name}_ra{z}', (gap[0] - x0, 0.06, 0.08), ((x0 + gap[0]) / 2, y + 0.06, z), m, bevel=0.02)
            box(f'{name}_rb{z}', (x1 - gap[1], 0.06, 0.08), ((gap[1] + x1) / 2, y + 0.06, z), m, bevel=0.02)
        else:
            box(f'{name}_r{z}', (x1 - x0, 0.06, 0.08), ((x0 + x1) / 2, y + 0.06, z), m, bevel=0.02)


def stop_sign(name, loc, rot_z=0):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    cylinder(name + '_p', 0.05, 2.6, (0, 0, 1.3), C('#9aa3ad', 0.3, metal=0.8), r, verts=12)
    cylinder(name + '_s', 0.42, 0.05, (0, -0.06, 2.6), gloss('stop', hexcol('#d6262f'), 0.3), r, verts=8, rot=(90, 22.5, 0))
    return r


def bench(name, loc, rot_z=0):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    wood = C('#a86a36', 0.6); iron = C('#2e3440', 0.4, metal=0.6)
    for k in range(3):
        box(name + f'_s{k}', (1.8, 0.14, 0.06), (0, -0.2 + k * 0.17, 0.48), wood, r, 0.02)
    for k in range(2):
        box(name + f'_b{k}', (1.8, 0.06, 0.13), (0, 0.24, 0.7 + k * 0.18), wood, r, 0.02)
    for s in (1, -1):
        box(name + f'_l{s}', (0.07, 0.55, 0.48), (s * 0.8, 0, 0.24), iron, r, 0.02)
    return r


def hoop(name, loc, rot_z=0):
    r = empty(name, loc); r.rotation_euler[2] = math.radians(rot_z)
    cylinder(name + '_p', 0.07, 3.0, (0, 0, 1.5), C('#2e3440', 0.4, metal=0.6), r, verts=12)
    box(name + '_bb', (1.2, 0.06, 0.8), (0, -0.2, 3.0), C('#ffffff', 0.4), r, 0.02)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.23, minor_radius=0.02)
    t = bpy.context.active_object; t.name = name + '_rim'
    for c in t.users_collection: c.objects.unlink(t)
    bpy.context.collection.objects.link(t); t.parent = r; t.location = (0, -0.48, 2.72)
    t.data.materials.append(C('#ff6a1a', 0.4))
    return r


def flag_bunting(name, x0, x1, y, z, n=14):
    cols = ['#ff2d6a', '#ffd000', '#16c8ff', '#2fc24a', '#a84dff', '#ff7a00']
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        sag = 0.5 * math.sin(math.pi * (i + 0.5) / n)
        box(f'{name}_{i}', (0.36, 0.02, 0.4), (x, y, z - sag - 0.2), C(cols[i % len(cols)], 0.5), bevel=0, rot=(0, 45, 0))


def hill(name, loc, sx, sy, sz, col='#58b947'):
    return sphere(name, 1.0, loc, C(col, 0.9), scale=(sx, sy, sz))


# ------------------------------------------------------------------ prototypes
HOUSE_STYLES = [
    dict(wall='#f7b6c8', roof='#b8402f', shutter='#2a2a30', door='#ffffff'),
    dict(wall='#ffd38a', roof='#3b3f4c', shutter='#5a3a2a', door='#2f62c9'),
    dict(wall='#a8dcf0', roof='#d6362f', shutter='#2f62c9', door='#f2c230'),
    dict(wall='#c9f0b0', roof='#8a4b2a', shutter='#2a2a30', door='#d6362f'),
    dict(wall='#f6e7b8', roof='#2f62c9', shutter='#2f8a3a', door='#ffffff'),
    dict(wall='#ffffff', roof='#4b4f5c', shutter='#2f62c9', door='#e2533f'),
    dict(wall='#d9c2f0', roof='#5a3a7a', shutter='#ffffff', door='#ffd000'),
    dict(wall='#ffc4a8', roof='#2f7d5b', shutter='#ffffff', door='#2f62c9'),
]


def house_proto(i):
    st = HOUSE_STYLES[i % len(HOUSE_STYLES)]
    return _proto(f'house{i}', lambda: town.house2(f'H{i}', (0, 0, 0), floors=1 if i in (3, 6) else 2,
                                                   h=4.0 if i in (3, 6) else 6.2, w=10 if i in (3, 6) else 9, **st))


def tree_proto(i):
    return _proto(f'tree{i}', lambda: town.tree(f'T{i}', (0, 0, 0), 1.0, random.Random(100 + i)))


def car_proto(i):
    cols = ['#e2533f', '#2f62c9', '#f2c230', '#ffffff', '#2fae6a', '#1d1d22']
    return _proto(f'car{i}', lambda: car(f'CAR{i}', cols[i % len(cols)]))


def bush_proto(i):
    return _proto(f'bush{i}', lambda: bush(f'B{i}', (0, 0, 0), 1.0, random.Random(200 + i)))


# ------------------------------------------------------------------ the neighborhood
def neighborhood(ox=0.0, seed=7, half=78, hero_x=0.0):
    """road along X (centre y=0, 10 wide), sidewalks, lawns, 2 rows of houses each side, cars, lamps, trees, props.
    The hero house (Miks's) sits on the north side at x=ox+hero_x (front door at y=+16.9)."""
    rnd = random.Random(seed)
    town.street(2 * half + 60, width=10, y=0)          # road + sidewalks (y 5..8.2) + dashed line
    for o in bpy.data.objects:                           # street() builds at x=0: shift it to ox
        if o.name.startswith(('road', 'dash', 'walk')) and o.parent is None and abs(o.location.x) < 200 and not o.get('_moved'):
            o.location.x += ox; o['_moved'] = 1
    town.crosswalk(ox + half - 8, width=10, y=0)
    lawn_edge = C('#c9bfa9', 0.8)
    xs = [ox - half + k * 13 for k in range(int(2 * half / 13) + 1)]
    for side in (1, -1):
        for k, x in enumerate(xs):
            hy = side * 21.0; rz = 0 if side > 0 else 180
            hi = (k * 3 + (0 if side > 0 else 5)) % 8
            if side > 0 and abs(x - (ox + hero_x)) < 1:
                hi = 2                                   # Miks's house: blue walls / red roof
            inst(f'nh{side}_{k}', house_proto(hi), (x, hy, 0), rz)
            fy = side * 16.9                              # front facade line
            # front path + driveway
            box(f'path{side}_{k}', (1.6, 8.6, 0.06), (x, side * 12.5, 0.03), lawn_edge, bevel=0)
            box(f'drive{side}_{k}', (3.2, 9.0, 0.05), (x + 5.4, side * 12.6, 0.025), C('#bdb6aa', 0.85), bevel=0)
            if rnd.random() < 0.45:
                inst(f'dcar{side}_{k}', car_proto(rnd.randrange(6)), (x + 5.4, side * 13.2, 0), 90 if side > 0 else -90)
            # picket fence along the lawn front, gap at the path and driveway
            if rnd.random() < 0.6:
                picket(f'pk{side}_{k}', x - 4.6, x + 3.5, side * 8.9, gap=(x - 1.0, x + 1.0))
            mailbox(f'mb{side}_{k}', (x + 1.4, side * 8.6, 0), 0 if side > 0 else 180, rnd.choice(['#2f62c9', '#1d1d22', '#d6362f', '#ffffff']))
            inst(f'bu{side}_{k}a', bush_proto(rnd.randrange(4)), (x - 3.0, side * 15.8, 0), 0, rnd.uniform(0.8, 1.1))
            inst(f'bu{side}_{k}b', bush_proto(rnd.randrange(4)), (x + 3.0, side * 15.8, 0), 0, rnd.uniform(0.8, 1.1))
            town.flowers(f'fl{side}_{k}', x - 3.8, x - 1.2, side * 14.8, rnd, n=6)
            if k % 2 == 0:
                inst(f'tr{side}_{k}', tree_proto(rnd.randrange(4)), (x + 6.5, side * 11.0, 0), rnd.uniform(0, 360), rnd.uniform(0.9, 1.2))
            if k % 3 == 1:
                town.lamp(f'lp{side}_{k}', (x - 6.5, side * 5.6, 0.3)).rotation_euler[2] = 0 if side > 0 else math.pi
            if k % 4 == 2:
                trash_bin(f'bin{side}_{k}', (x + 3.6, side * 8.0, 0.3), rnd.choice(['#2f8a3a', '#2f62c9', '#4b4f5c']))
            if k % 5 == 3:
                hydrant(f'hy{side}_{k}', (x - 2.5, side * 7.6, 0.3))
            if rnd.random() < 0.35:                   # parked on the street
                inst(f'pcar{side}_{k}', car_proto(rnd.randrange(6)), (x + rnd.uniform(-3, 3), side * 3.4, 0.05), 0 if side < 0 else 180)
            # backyard fence + back row of houses (rooftops in the aerials)
            box(f'byf{side}_{k}', (12.6, 0.12, 1.6), (x, side * 28.0, 0.8), C('#b88a5a', 0.8), bevel=0.02)
            inst(f'bh{side}_{k}', house_proto((hi + 3) % 8), (x + 6.5, side * 41.0, 0), 180 if side > 0 else 0)
            if k % 2:
                inst(f'btr{side}_{k}', tree_proto(rnd.randrange(4)), (x + 2, side * 33.0, 0), rnd.uniform(0, 360), rnd.uniform(1.0, 1.4))
    hoop('hoop', (ox + hero_x + 5.4, 17.2, 0), 180)
    stop_sign('stop1', (ox + half - 13, -6.2, 0.3), 180)
    stop_sign('stop2', (ox + half - 3, 6.2, 0.3), 0)
    flag_bunting('bunt', ox - 20, ox + 20, 6.0, 5.2)
    # far hills + tree clusters + third row of rooftops
    for j in range(14):
        hill(f'hill{j}', (ox - 210 + j * 32, rnd.choice((1, -1)) * rnd.uniform(110, 140), -6), rnd.uniform(30, 48), rnd.uniform(18, 26), rnd.uniform(14, 24),
             rnd.choice(['#58b947', '#4ea83f', '#67c255']))
    for j in range(60):
        side = rnd.choice((1, -1))
        inst(f'far{j}', tree_proto(rnd.randrange(4)), (ox + rnd.uniform(-180, 180), side * rnd.uniform(52, 95), 0), rnd.uniform(0, 360), rnd.uniform(1.3, 2.2))
    for j in range(24):
        side = rnd.choice((1, -1))
        inst(f'far_h{j}', house_proto(rnd.randrange(8)), (ox + rnd.uniform(-170, 170), side * rnd.uniform(60, 90), 0), rnd.uniform(-20, 20) + (0 if side < 0 else 180))
