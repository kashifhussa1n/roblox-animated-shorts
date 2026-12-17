"""Procedural toy-town set pieces. Street runs along X at y=0; houses line y>0 (north side) and y<0."""
import bpy, math, random
from rig import box, cylinder, sphere, mat, gloss, brick_mat, hexcol, empty, pbr_mat

C = lambda h, r=0.6, **k: mat('c' + h, hexcol(h), r, **k)


def ground(size=1200, color='#5fcf4f', toon=True):
    g = box('ground', (size, size, 1), (0, 0, -0.5), C(color, 0.9) if toon else pbr_mat('grass', 'leafy_grass', 3.0, hexcol('#7fd34e'), 0.55, 1.0, 0.6), bevel=0)
    return g


def street(length=200, width=9, y=0.0):
    box('road', (length, width, 0.1), (0, y, 0.0), pbr_mat('asphalt', 'asphalt_02', 5.0, hexcol('#5a5d68'), 0.3, 1.0, 0.5), bevel=0)
    # dashed center line
    for i in range(int(length / 4)):
        x = -length / 2 + i * 4 + 1
        box(f'dash{i}', (1.8, 0.18, 0.02), (x, y, 0.06), C('#f2d24b', 0.5), bevel=0)
    # sidewalks with curbs
    for s in (1, -1):
        box(f'walk{s}', (length, 3.2, 0.3), (0, y + s * (width / 2 + 1.6), 0.15), pbr_mat('concrete', 'concrete_pavement', 3.2, hexcol('#d8d2c6'), 0.2, 1.0, 0.6), bevel=0.04)


def crosswalk(x, width=9, y=0):
    for i in range(7):
        box(f'zebra{x}_{i}', (3.2, 0.6, 0.02), (x, y - width / 2 + 0.8 + i * 1.25, 0.06), C('#f4f4f0', 0.5), bevel=0)


HOUSE_COLS = ['#e86a5f', '#f2b84b', '#7cc6de', '#9ad17a', '#f4f0e6', '#c49be0', '#f59bb4', '#7fa7ef']
ROOF_COLS = ['#3c5aa6', '#b23a3a', '#4b4f5c', '#2f7d5b', '#8a4b2a']


def house(name, loc, w=8, d=7, h=5.5, col=None, roof=None, rot_z=0, rnd=None, door_side=-1):
    rnd = rnd or random.Random(hash(name) & 0xffff)
    col = col or rnd.choice(HOUSE_COLS); roof = roof or rnd.choice(ROOF_COLS)
    root = empty(name, loc); root.rotation_euler[2] = math.radians(rot_z)
    box(name + '_body', (w, d, h), (0, 0, h / 2), C(col, 0.7), root, 0.08)
    # gable roof: wall-colored prism + two overhanging slabs
    pitch = 33; rh = math.tan(math.radians(pitch)) * d / 2
    prism(name + '_gable', w - 0.02, d, rh, (0, 0, h), C(col, 0.7), root)
    rl = (d / 2) / math.cos(math.radians(pitch)) + 0.7
    for s in (1, -1):
        cy = s * (d / 4 + 0.3 * math.cos(math.radians(pitch)))
        cz = h + rh / 2 + 0.2
        box(name + f'_roof{s}', (w + 0.9, rl, 0.34), (0, cy, cz), C(roof, 0.55), root, 0.06, rot=(-s * pitch, 0, 0))
    # door + windows on front (y = door_side * d/2)
    fy = door_side * (d / 2 + 0.05)
    box(name + '_door', (1.3, 0.15, 2.3), (0, fy, 1.15), C('#6b3f2a', 0.5), root, 0.05)
    box(name + '_knob', (0.12, 0.12, 0.12), (0.45, fy + door_side * 0.1, 1.15), C('#e8c35a', 0.25, metal=1.0), root, 0.04)
    glass = mat('glass', hexcol('#9fd4f2'), 0.08, emit=0.4)
    frame = C('#ffffff', 0.5)
    for wx in (-w / 2 + 1.6, w / 2 - 1.6):
        for wz in (1.6, 3.9) if h > 4.5 else (1.6,):
            box(name + f'_wf{wx}{wz}', (1.7, 0.14, 1.5), (wx, fy, wz), frame, root, 0.04)
            box(name + f'_wg{wx}{wz}', (1.4, 0.17, 1.2), (wx, fy, wz), glass, root, 0.02)
            box(name + f'_wb{wx}{wz}', (0.08, 0.19, 1.2), (wx, fy, wz), frame, root, 0.0)
    box(name + '_upwin', (1.4, 0.14, 1.2), (0, fy, 3.9), frame, root, 0.04)
    box(name + '_upglass', (1.15, 0.17, 0.95), (0, fy, 3.9), glass, root, 0.02)
    if rnd.random() < 0.6:
        box(name + '_chim', (0.8, 0.8, 2.2), (w / 2 - 1.5, d / 4, h + 1.6), C('#a14d3a', 0.8), root, 0.05)
    # path + step
    box(name + '_step', (2.0, 1.0, 0.25), (0, fy + door_side * 0.5, 0.12), C('#bdb6aa', 0.8), root, 0.04)
    return root


def prism(name, w, d, rh, loc, material, parent=None):
    """triangular prism along X: base width d (Y), height rh, base at loc z"""
    me = bpy.data.meshes.new(name)
    x = w / 2; y = d / 2
    v = [(-x, -y, 0), (-x, y, 0), (-x, 0, rh), (x, -y, 0), (x, y, 0), (x, 0, rh)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (0, 2, 5, 3), (1, 4, 5, 2)]
    me.from_pydata(v, [], f); me.update(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.parent = parent; o.location = loc
    return o


def fence(name, x0, x1, y, h=0.9, col='#ffffff'):
    m = C(col, 0.6); n = int((x1 - x0) / 0.5)
    for i in range(n + 1):
        box(f'{name}_p{i}', (0.14, 0.14, h), (x0 + i * 0.5, y, h / 2), m, bevel=0.03)
    for z in (h * 0.35, h * 0.75):
        box(f'{name}_r{z}', (x1 - x0, 0.08, 0.1), ((x0 + x1) / 2, y, z), m, bevel=0.02)


def tree(name, loc, s=1.0, rnd=None):
    rnd = rnd or random.Random(hash(name) & 0xffff)
    root = empty(name, loc); root.scale = (s,) * 3; root.rotation_euler[2] = rnd.uniform(0, 6.28)
    box(name + '_trunk', (0.6, 0.6, 3.0), (0, 0, 1.5), C('#7a4e2e', 0.85), root, 0.08)
    greens = ['#3f9c3a', '#4fb043', '#2f8a3a', '#5cbd4f']
    for i in range(rnd.randint(3, 5)):
        sz = rnd.uniform(1.8, 2.8)
        box(name + f'_leaf{i}', (sz, sz, sz * 0.9), (rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), 3.4 + rnd.uniform(0, 1.6)),
            C(rnd.choice(greens), 0.7), root, 0.3, rot=(0, 0, rnd.uniform(0, 90)))
    return root


def lamp(name, loc):
    root = empty(name, loc)
    cylinder(name + '_pole', 0.09, 5.0, (0, 0, 2.5), C('#2e3440', 0.35, metal=0.6), root, verts=16)
    box(name + '_arm', (0.12, 1.2, 0.12), (0, -0.55, 4.95), C('#2e3440', 0.35, metal=0.6), root, 0.03)
    box(name + '_head', (0.5, 0.7, 0.25), (0, -1.1, 4.85), C('#2e3440', 0.35, metal=0.6), root, 0.06)
    box(name + '_bulb', (0.38, 0.5, 0.06), (0, -1.1, 4.71), mat('bulb', hexcol('#fff3c4'), 0.2, emit=3.0), root, 0.02)
    return root


def bus(name, loc, rot_z=0):
    root = empty(name, loc); root.rotation_euler[2] = math.radians(rot_z)
    Y = C('#f5b21b', 0.45, coat=0.6)
    box(name + '_body', (11, 2.6, 2.6), (0, 0, 1.9), Y, root, 0.25)
    box(name + '_hood', (2.0, 2.4, 1.4), (6.2, 0, 1.3), Y, root, 0.2)
    box(name + '_stripe', (11.05, 2.65, 0.14), (0, 0, 1.5), C('#1d1d1f', 0.5), root, 0.02)
    glass = mat('busglass', hexcol('#2b3a4a'), 0.1)
    for i in range(7):
        for s in (1, -1):
            box(name + f'_win{i}{s}', (1.15, 0.06, 0.8), (-4.4 + i * 1.4, s * 1.3, 2.55), glass, root, 0.04)
    box(name + '_wind', (0.08, 2.2, 1.0), (5.5, 0, 2.6), glass, root, 0.05)
    for x in (-3.5, 4.8):
        for s in (1, -1):
            cylinder(name + f'_wh{x}{s}', 0.55, 0.4, (x, s * 1.25, 0.55), C('#18181b', 0.8), root, rot=(90, 0, 0), bevel=0.08)
            cylinder(name + f'_hub{x}{s}', 0.25, 0.42, (x, s * 1.25, 0.55), C('#c7c7c7', 0.3, metal=1.0), root, rot=(90, 0, 0), bevel=0.03)
    box(name + '_sign', (0.08, 1.6, 0.4), (5.52, 0, 3.0), C('#1d1d1f', 0.5), root, 0.02)
    for s in (1, -1):
        box(name + f'_lamp{s}', (0.08, 0.3, 0.3), (7.22, s * 0.85, 1.4), mat('headl', hexcol('#fff6d8'), 0.2, emit=2.0), root, 0.05)
    return root


def teacup(name, loc, s=1.0):
    root = empty(name, loc); root.scale = (s,) * 3
    china = C('#fbfaf6', 0.2, coat=1.0); blue = C('#5f86d8', 0.3)
    cylinder(name + '_saucer', 0.75, 0.06, (0, 0, 0.03), china, root, verts=48, bevel=0.025)
    # cup: tapered from stacked cylinders
    for i in range(6):
        r = 0.36 + i * 0.045
        cylinder(name + f'_c{i}', r, 0.12, (0, 0, 0.12 + i * 0.11), china, root, verts=48, bevel=0.02)
    cylinder(name + '_band', 0.6, 0.07, (0, 0, 0.62), blue, root, verts=48, bevel=0.02)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05)
    h = bpy.context.active_object; h.name = name + '_handle'
    h.parent = root; h.location = (0.66, 0, 0.42); h.rotation_euler = (math.radians(90), 0, 0)
    h.data.materials.append(china); h.data.shade_smooth()
    return root


def cloud(name, loc, s=1.0, rnd=None):
    rnd = rnd or random.Random(hash(name) & 0xffff)
    root = empty(name, loc); root.scale = (s,) * 3
    w = mat('cloud', hexcol('#ffffff'), 0.9, emit=0.6)
    for i in range(5):
        r = rnd.uniform(2, 4)
        sphere(name + f'_p{i}', r, (i * 3 - 6, rnd.uniform(-1, 1), rnd.uniform(-0.5, 1.5)), w, root)
    return root


def neighborhood(seed=1, length=120, x_center=0, both_sides=True):
    rnd = random.Random(seed)
    ground(); street(length + 40)
    x = x_center - length / 2
    i = 0
    while x < x_center + length / 2:
        w = rnd.uniform(7, 9.5)
        house(f'hN{i}', (x + w / 2, 13.5, 0.3), w=w, d=rnd.uniform(6.5, 8), h=rnd.uniform(5, 6.2), rnd=rnd, door_side=-1)
        if rnd.random() < 0.7:
            tree(f'tN{i}', (x + w + 1.2, 9.6, 0.3), rnd.uniform(0.8, 1.15), rnd)
        fence(f'fN{i}', x + 0.3, x + w - 0.3, 8.0)
        if both_sides:
            w2 = rnd.uniform(7, 9.5)
            house(f'hS{i}', (x + w2 / 2, -19.0, 0.3), w=w2, d=rnd.uniform(6.5, 8), h=rnd.uniform(5, 6.2), rnd=rnd, rot_z=0, door_side=1)
            if rnd.random() < 0.6:
                tree(f'tS{i}', (x + w2 + 1.2, -14.5, 0.3), rnd.uniform(0.8, 1.15), rnd)
        if i % 3 == 0:
            lamp(f'lN{i}', (x, 6.4, 0.3))
        x += max(w, w2 if both_sides else 0) + 3.0
        i += 1
    # distant tree line
    for j in range(40):
        tree(f'far{j}', (rnd.uniform(-90, 90), rnd.choice((rnd.uniform(26, 60), rnd.uniform(-80, -32))), 0), rnd.uniform(1.2, 2.0), rnd)


def house2(name, loc, w=9, d=8, h=6.2, wall='#f6e7b8', trim='#ffffff', roof='#d6362f', shutter='#2f62c9', door='#f2c230',
           rot_z=0, rnd=None, floors=2, gable_front=True):
    """Detailed goopie-style house: corner trim, shutters, flower boxes, brick-edged gable, porch."""
    rnd = rnd or random.Random(hash(name) & 0xffff)
    root = empty(name, loc); root.rotation_euler[2] = math.radians(rot_z)
    mw, mt, mr, ms = C(wall, 0.7), gloss('trim' + trim, hexcol(trim), 0.3, 0.2), gloss('roof' + roof, hexcol(roof), 0.28, 0.3), gloss('sh' + shutter, hexcol(shutter), 0.25, 0.4)
    box(name + '_body', (w, d, h), (0, 0, h / 2), mw, root, 0.03)
    # siding lines
    for i in range(int(h / 0.42)):
        box(name + f'_sd{i}', (w + 0.06, d + 0.06, 0.2), (0, 0, 0.12 + i * 0.42), mw, root, 0.035, segs=2)
    for sx in (1, -1):
        for sy in (1, -1):
            box(name + f'_corner{sx}{sy}', (0.28, 0.28, h), (sx * w / 2, sy * d / 2, h / 2), mt, root, 0.03)
    box(name + '_belt', (w + 0.2, d + 0.2, 0.22), (0, 0, h), mt, root, 0.03)
    # roof (ridge along Y when gable_front, so the triangle faces the camera)
    pitch = 34
    span = w if gable_front else d; run = d if gable_front else w
    rh = math.tan(math.radians(pitch)) * span / 2
    groof = empty(name + '_roofpivot', (0, 0, h + 0.1), root); groof.rotation_euler[2] = math.radians(90 if gable_front else 0)
    prism(name + '_gable', run - 0.05, span, rh, (0, 0, 0), mw, groof)
    rl = (span / 2) / math.cos(math.radians(pitch)) + 0.6
    brick = brick_mat()
    for s in (1, -1):
        cy = s * (span / 4 + 0.3 * math.cos(math.radians(pitch))); cz = rh / 2 + 0.2
        box(name + f'_roof{s}', (run + 1.0, rl, 0.3), (0, cy, cz), mr, groof, 0.05, rot=(-s * pitch, 0, 0))
        for e in (1, -1):
            box(name + f'_fascia{s}{e}', (0.3, rl + 0.1, 0.75), (e * (run / 2 + 0.55), cy, cz - 0.02), brick, groof, 0.04, rot=(-s * pitch, 0, 0))
    vent_z = h + 0.1 + rh * 0.42
    # front facade at -Y
    fy = -d / 2 - 0.06
    def window(tag, x, z, ww=1.6, wh=1.7):
        for e in (1, -1):   # chunky bevelled frame pieces that cast shadows
            box(name + f'_wfv{tag}{e}', (0.2, 0.34, wh + 0.4), (x + e * (ww / 2 + 0.1), fy - 0.08, z), mt, root, 0.06)
            box(name + f'_wfh{tag}{e}', (ww + 0.4, 0.34, 0.2), (x, fy - 0.08, z + e * (wh / 2 + 0.1)), mt, root, 0.06)
        box(name + f'_wg{tag}', (ww, 0.12, wh), (x, fy + 0.04, z), gloss('glass3', hexcol('#a9dcf7'), 0.04, 1.0, emit=0.15), root, 0.0)
        box(name + f'_wv{tag}', (0.1, 0.22, wh), (x, fy - 0.03, z), mt, root, 0.03)
        box(name + f'_wh{tag}', (ww, 0.22, 0.1), (x, fy - 0.03, z + wh * 0.12), mt, root, 0.03)
        for s in (1, -1):
            sh = box(name + f'_sh{tag}{s}', (0.55, 0.12, wh + 0.2), (x + s * (ww / 2 + 0.45), fy - 0.02, z), ms, root, 0.03)
            for k in range(5):
                box(name + f'_slat{tag}{s}{k}', (0.5, 0.04, 0.05), (x + s * (ww / 2 + 0.45), fy - 0.09, z - wh / 2 + 0.25 + k * wh / 5.5), C('#244fa6', 0.5), root, 0.0)
        box(name + f'_sill{tag}', (ww + 0.5, 0.35, 0.12), (x, fy - 0.15, z - wh / 2 - 0.15), mt, root, 0.03)
        if z < 3:
            box(name + f'_fbox{tag}', (ww + 0.2, 0.4, 0.35), (x, fy - 0.3, z - wh / 2 - 0.4), C('#8a5a33', 0.8), root, 0.04)
            cols = ['#ff2d6a', '#ffd000', '#a84dff', '#ff7a00', '#ffffff', '#ff3b3b']
            for k in range(9):
                fx = x - ww / 2 + 0.1 + k * (ww / 8.5)
                gem(name + f'_fl{tag}{k}', 0.13, (fx, fy - 0.32 + rnd.uniform(-0.08, 0.08), z - wh / 2 - 0.12 + rnd.uniform(0, 0.12)),
                    rnd.choice(cols), root, rnd)
                gem(name + f'_lf{tag}{k}', 0.1, (fx + 0.06, fy - 0.38, z - wh / 2 - 0.24), '#2fc24a', root, rnd, squash=0.6)
    window('a', -w / 2 + 1.9, 1.9); window('b', w / 2 - 1.9, 1.9)
    if floors > 1:
        window('c', -w / 2 + 1.9, 4.6); window('d', w / 2 - 1.9, 4.6)
    # gable decoration: round vent
    cylinder(name + '_vent', 0.55, 0.15, (0, fy + 0.02, vent_z), mt, root, verts=32, rot=(90, 0, 0))
    # door + porch
    box(name + '_doorframe', (1.7, 0.18, 2.75), (0, fy, 1.4), mt, root, 0.04)
    box(name + '_door', (1.3, 0.22, 2.4), (0, fy, 1.25), gloss('door' + door, hexcol(door), 0.22, 0.5), root, 0.04)
    for k in range(2):
        box(name + f'_dpanel{k}', (0.85, 0.06, 0.8), (0, fy - 0.13, 0.7 + k * 1.05), gloss('door' + door, hexcol(door), 0.22, 0.5), root, 0.03)
    box(name + '_knob', (0.12, 0.12, 0.12), (0.45, fy - 0.15, 1.2), C('#d9b24a', 0.25, metal=1.0), root, 0.04)
    box(name + '_porch', (3.4, 2.2, 0.3), (0, fy - 1.1, 0.15), C('#e8e2d6', 0.7), root, 0.04)
    box(name + '_awning', (3.2, 1.8, 0.18), (0, fy - 0.9, 3.0), mt, root, 0.04)
    for s in (1, -1):
        cylinder(name + f'_col{s}', 0.11, 2.75, (s * 1.4, fy - 1.7, 1.6), mt, root, verts=16)
    return root


def gem(name, r, loc, col, parent, rnd, squash=1.0):
    """faceted low-poly glossy flower head / leaf (flat shaded like goopie's)"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    bpy.context.collection.objects.link(o)
    o.parent = parent; o.location = loc; o.scale = (1, 1, squash)
    o.rotation_euler = (rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 6))
    o.data.materials.append(gloss('gem' + col, hexcol(col), 0.18, 0.8, emit=0.15))
    o.data.shade_flat()
    return o


def flowers(name, x0, x1, y, rnd=None, n=None):
    rnd = rnd or random.Random(hash(name) & 0xffff)
    cols = ['#ff2d6a', '#ffd000', '#a84dff', '#ff7a00', '#ffffff', '#16c8ff', '#ff3b3b']
    n = n or int((x1 - x0) * 3)
    for k in range(n):
        x = rnd.uniform(x0, x1); yy = y + rnd.uniform(-0.3, 0.3)
        cylinder(f'{name}_st{k}', 0.025, 0.4, (x, yy, 0.2), C('#2fae3f', 0.5), verts=6, bevel=0)
        gem(f'{name}_fl{k}', 0.14, (x, yy, 0.45), rnd.choice(cols), None, rnd)
        gem(f'{name}_lf{k}', 0.11, (x + 0.07, yy, 0.18), '#2fc24a', None, rnd, squash=0.6)
