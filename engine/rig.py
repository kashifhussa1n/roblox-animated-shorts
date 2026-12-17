"""Core library: scene setup, materials, original blocky characters, procedural animation, camera.
Units are meters. A scale-1 character is 2.0 m tall. All characters face -Y by default."""
import bpy, math, os, random
from mathutils import Vector, Euler

# ---- portable paths: everything lives next to the engine unless the environment says otherwise
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("RSS_PROJECT", SKILL_DIR)
TEX = os.environ.get("RSS_TEX", os.path.join(SKILL_DIR, "assets", "tex"))
HDRI = os.path.join(SKILL_DIR, "assets", "hdri")
_FONT_DIRS = [d for d in os.environ.get("RSS_FONT_DIRS", "").split(os.pathsep) if d] + [
    os.path.join(SKILL_DIR, "assets", "fonts"), r"C:\Windows\Fonts", os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts"),
    "/Library/Fonts", "/System/Library/Fonts", "/System/Library/Fonts/Supplemental", os.path.expanduser("~/Library/Fonts"),
    "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype", "/usr/share/fonts", os.path.expanduser("~/.fonts")]
# logical font -> candidate file names (first hit wins). RSS_TITLE_FONT overrides the bold display font.
FONT_ALIASES = {
    "title": [os.environ.get("RSS_TITLE_FONT", ""), "Artegra Soft Black.ttf", "ArtegraSoft-Black.ttf", "LilitaOne-Regular.ttf", "arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "comic": ["comicbd.ttf", "Comic Sans MS Bold.ttf", "ComicNeue-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "impact": ["impact.ttf", "Impact.ttf", "Anton-Regular.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
    "symbol": ["seguisym.ttf", "Apple Symbols.ttf", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
}


def font_path(name):
    """resolve a logical font ('title', 'bold', 'comic', 'impact', 'symbol'), a file name or a full path; None = Blender's built-in"""
    if name and os.path.isabs(name) and os.path.exists(name):
        return name
    cands = FONT_ALIASES.get(name, [name])
    for c in cands:
        if not c:
            continue
        if os.path.isabs(c) and os.path.exists(c):
            return c
        for d in _FONT_DIRS:
            p = os.path.join(d, c)
            if os.path.exists(p):
                return p
    return None


def load_font(name):
    p = font_path(name)
    if p:
        try:
            return bpy.data.fonts.load(p, check_existing=True)
        except Exception:
            pass
    return bpy.data.fonts.get("Bfont Regular") or bpy.data.fonts.load("<builtin>")
FPS = 30

FACE = dict(neutral=0, talk=1, happy=2, happy_talk=3, shocked=4, sad=5, sad_talk=6, angry=7,
            angry_talk=8, smug=9, scared=10, scared_talk=11, blink=12, determined=13, det_talk=14, bored=15)
TALK_OF = {0: 1, 2: 3, 5: 6, 7: 8, 10: 11, 13: 14, 4: 4, 9: 1, 15: 1, 12: 1}


# --------------------------------------------------------------------------- scene
def reset_scene(res=(1080, 1920), engine='BLENDER_EEVEE_NEXT', samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = -0.3
    sc.view_settings.gamma = 1.0
    _glow_compositor(sc)
    if engine == 'BLENDER_EEVEE_NEXT':
        ee = sc.eevee
        ee.taa_render_samples = samples
        ee.use_raytracing = True
        ee.ray_tracing_method = 'SCREEN'
        ee.ray_tracing_options.resolution_scale = '1'
        ee.use_shadows = True
        ee.shadow_ray_count = 2
        ee.shadow_step_count = 8
        ee.use_fast_gi = True
        ee.fast_gi_method = 'GLOBAL_ILLUMINATION'
        ee.fast_gi_distance = 2.0
        ee.ray_tracing_options.trace_max_roughness = 0.6
        ee.use_shadow_jitter_viewport = False
        ee.shadow_resolution_scale = 1.0
        sc.render.filter_size = 0.9
        ee.volumetric_tile_size = '4'
    else:
        sc.cycles.device = 'GPU'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    return sc


def _glow_compositor(sc, mix=-0.85, threshold=1.05, size=7):
    sc.use_nodes = True
    nt = sc.node_tree; nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers'); comp = nt.nodes.new('CompositorNodeComposite')
    g = nt.nodes.new('CompositorNodeGlare'); g.glare_type = 'FOG_GLOW'; g.quality = 'HIGH'
    g.mix = mix; g.threshold = threshold; g.size = size
    cc = nt.nodes.new('CompositorNodeColorCorrection'); cc.master_saturation = 1.1; cc.master_contrast = 1.04
    sh = nt.nodes.new('CompositorNodeFilter'); sh.filter_type = 'SHARPEN_DIAMOND'; sh.inputs['Fac'].default_value = 0.12
    nt.links.new(rl.outputs['Image'], g.inputs['Image'])
    nt.links.new(g.outputs['Image'], sh.inputs['Image'])
    nt.links.new(sh.outputs['Image'], cc.inputs['Image'])
    nt.links.new(cc.outputs['Image'], comp.inputs['Image'])


def world_toon_sky(zenith='#2459c4', horizon='#7ab4ea', ambient='#cfe3ff', ambient_strength=0.9, clouds=True, cloud_scale=0.55):
    """Game-style sky: what the camera sees is a bright gradient with wispy streak clouds;
    what lights the scene is a soft bright ambient (lifts shadows like goopie's look)."""
    w = bpy.data.worlds.new('ToonSky'); bpy.context.scene.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputWorld')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs[0])
    # Generated on world = view direction; z = elevation
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*hexcol(horizon), 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (*hexcol(zenith), 1)
    L(sep.outputs['Z'], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    if clouds:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cloud_scale, cloud_scale * 3.5, cloud_scale * 6)
        L(tc.outputs['Generated'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5; nz.inputs['Detail'].default_value = 6
        nz.inputs['Roughness'].default_value = 0.62
        L(mp.outputs['Vector'], nz.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB')
        cr.color_ramp.elements[0].position = 0.58; cr.color_ramp.elements[0].color = (0, 0, 0, 1)
        cr.color_ramp.elements[1].position = 0.8; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        L(nz.outputs['Fac'], cr.inputs['Fac'])
        hm = nt.nodes.new('ShaderNodeMapRange'); hm.inputs['From Min'].default_value = 0.0; hm.inputs['From Max'].default_value = 0.25
        L(sep.outputs['Z'], hm.inputs['Value'])
        cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'
        L(cr.outputs['Color'], cm.inputs[0]); L(hm.outputs['Result'], cm.inputs[1])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs[7].default_value = (1, 1, 1, 1)
        L(cm.outputs[0], mix.inputs[0]); L(col, mix.inputs[6]); col = mix.outputs[2]
    bg_cam = nt.nodes.new('ShaderNodeBackground'); bg_cam.inputs[1].default_value = 1.0; L(col, bg_cam.inputs[0])
    bg_amb = nt.nodes.new('ShaderNodeBackground'); bg_amb.inputs[0].default_value = (*hexcol(ambient), 1)
    bg_amb.inputs[1].default_value = ambient_strength
    lp = nt.nodes.new('ShaderNodeLightPath')
    ms = nt.nodes.new('ShaderNodeMixShader')
    L(lp.outputs['Is Camera Ray'], ms.inputs[0]); L(bg_amb.outputs[0], ms.inputs[1]); L(bg_cam.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out.inputs[0])
    return w


def world_hdri(name='sky_day.hdr', strength=1.0, rot_deg=0.0, sky_tint=None):
    w = bpy.data.worlds.new('World'); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(HDRI, name))
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(rot_deg)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    if sky_tint:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0; mix.inputs[7].default_value = (*sky_tint, 1)
        nt.links.new(env.outputs['Color'], mix.inputs[6]); nt.links.new(mix.outputs[2], bg.inputs[0])
    else:
        nt.links.new(env.outputs['Color'], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


def sun(rot=(50, 0, 35), energy=4.0, color=(1.0, 0.95, 0.88), angle=2.0):
    d = bpy.data.lights.new('Sun', 'SUN'); d.energy = energy; d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new('Sun', d); bpy.context.collection.objects.link(o)
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


def area_light(loc, rot, size=3, energy=300, color=(1, 1, 1), name='Fill'):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


# --------------------------------------------------------------------------- materials
_MATS = {}


def mat(name, color, rough=0.55, metal=0.0, emit=0.0, sss=0.0, alpha=1.0, coat=0.0):
    key = (name, tuple(color), rough, metal, emit, alpha)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    _MATS[key] = m
    return m


def gloss(name, color, rough=0.22, coat=0.4, **k):
    """glossy toy plastic: crisp highlight + clear coat"""
    return mat(name, color, rough, coat=coat, **k)


def brick_mat(name='brick', col='#c9402c', mortar='#8a2a1d', scale=1.5):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale
    br.inputs['Color1'].default_value = (*hexcol(col), 1)
    c2 = hexcol(col); br.inputs['Color2'].default_value = (c2[0] * 0.8, c2[1] * 0.8, c2[2] * 0.8, 1)
    br.inputs['Mortar'].default_value = (*hexcol(mortar), 1); br.inputs['Mortar Size'].default_value = 0.03
    br.inputs['Brick Width'].default_value = 0.6; br.inputs['Row Height'].default_value = 0.28
    br.offset = 0.5
    L(tc.outputs['Object'], br.inputs['Vector']); L(br.outputs['Color'], b.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; bump.invert = True
    L(br.outputs['Fac'], bump.inputs['Height']); L(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.6
    _MATS[name] = m
    return m


def hexcol(h):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def pbr_mat(name, prefix, size_m=4.0, tint=(1, 1, 1), tint_amt=0.0, rough_mul=1.0, bump=1.0):
    """tiling PBR texture projected from world XY (for ground-like surfaces)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size_m,) * 3
    L(geo.outputs['Position'], mp.inputs['Vector'])
    if not os.path.exists(os.path.join(TEX, f'{prefix}_diff_2k.jpg')):      # textures not installed: flat colour fallback
        b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = min(1.0, 0.8 * rough_mul)
        _MATS[name] = m
        return m
    def img(suffix, non_color):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(TEX, f'{prefix}_{suffix}_2k.jpg'), check_existing=True)
        if non_color:
            t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = 0.25
        L(mp.outputs['Vector'], t.inputs['Vector']); return t
    d = img('diff', False); r = img('rough', True); n = img('nor_gl', True)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = tint_amt; mix.inputs[7].default_value = (*tint, 1)
    L(d.outputs['Color'], mix.inputs[6]); L(mix.outputs[2], b.inputs['Base Color'])
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul
    L(r.outputs['Color'], rm.inputs[0]); L(rm.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    L(n.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    _MATS[name] = m
    return m


# --------------------------------------------------------------------------- geometry
def _link(o, coll=None):
    (coll or bpy.context.collection).objects.link(o)
    return o


def empty(name, loc=(0, 0, 0), parent=None, coll=None):
    o = bpy.data.objects.new(name, None); o.empty_display_size = 0.2
    _link(o, coll); o.parent = parent; o.location = loc
    return o


def box(name, size, loc=(0, 0, 0), material=None, parent=None, bevel=0.06, segs=3, coll=None, rot=(0, 0, 0)):
    """box centered at loc (in parent space). size = full extents."""
    me = bpy.data.meshes.new(name)
    sx, sy, sz = [s / 2 for s in size]
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); _link(o, coll)
    o.parent = parent; o.location = loc; o.rotation_euler = Euler([math.radians(a) for a in rot])
    if material:
        me.materials.append(material)
    if bevel > 0:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = min(bevel, min(size) * 0.49); md.segments = segs
        md.limit_method = 'NONE'
        me.shade_smooth() if hasattr(me, 'shade_smooth') else None
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def cylinder(name, r, h, loc=(0, 0, 0), material=None, parent=None, verts=32, bevel=0.02, coll=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    _link(o, coll); o.parent = parent; o.location = loc
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    if material:
        o.data.materials.append(material)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    o.data.shade_smooth()
    return o


def sphere(name, r, loc=(0, 0, 0), material=None, parent=None, coll=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.active_object; o.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    _link(o, coll); o.parent = parent; o.location = loc; o.scale = scale
    if material:
        o.data.materials.append(material)
    o.data.shade_smooth()
    return o


# --------------------------------------------------------------------------- face material
_FACE_IMG = None


_ATLASES = {}


def face_material(name, skin_rgb, fw=0.86, fh=0.8, zc=-0.02, atlas='faces.png'):
    """Opaque skull material: skin color with the face atlas projected onto the front (-Y) of the head,
    in the skull's object space, so it wraps the rounded bevel and never floats."""
    if atlas not in _ATLASES:
        _ATLASES[atlas] = bpy.data.images.load(os.path.join(TEX, atlas))
    _FACE_IMG = _ATLASES[atlas]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    b.inputs['Roughness'].default_value = 0.5
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); L(sep.outputs['X'], comb.inputs['X']); L(sep.outputs['Z'], comb.inputs['Y'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.data_type = 'FLOAT_VECTOR'; mr.clamp = True
    mr.inputs[7].default_value = (-fw / 2, zc - fh / 2, 0)
    mr.inputs[8].default_value = (fw / 2, zc + fh / 2, 1)
    mr.inputs[9].default_value = (0.002, 0.002, 0)
    mr.inputs[10].default_value = (0.998, 0.998, 1)
    L(comb.outputs[0], mr.inputs[6])
    mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'FaceMap'
    mp.inputs['Scale'].default_value = (0.25, 0.25, 1)
    L(mr.outputs[1], mp.inputs['Vector'])
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = _FACE_IMG; tx.interpolation = 'Cubic'; tx.extension = 'EXTEND'
    L(mp.outputs['Vector'], tx.inputs['Vector'])
    # only on the front-facing part of the head (object-space normal.y < 0)
    nsep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'], nsep.inputs[0])
    front = nt.nodes.new('ShaderNodeMapRange'); front.clamp = True
    front.inputs['From Min'].default_value = -0.35; front.inputs['From Max'].default_value = -0.6
    L(nsep.outputs['Y'], front.inputs['Value'])
    fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    L(tx.outputs['Alpha'], fac.inputs[0]); L(front.outputs['Result'], fac.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*skin_rgb, 1)
    L(fac.outputs[0], mix.inputs[0]); L(tx.outputs['Color'], mix.inputs[7])
    L(mix.outputs[2], b.inputs['Base Color'])
    # ink is glossier than skin
    rr = nt.nodes.new('ShaderNodeMapRange'); L(fac.outputs[0], rr.inputs['Value'])
    rr.inputs['To Min'].default_value = 0.5; rr.inputs['To Max'].default_value = 0.6
    b.inputs['Specular IOR Level'].default_value = 0.3
    L(rr.outputs['Result'], b.inputs['Roughness'])
    return m


def set_face(actor, frame, idx):
    if getattr(actor, 'layered', False):        # old API on the new layered faces
        return set_expr(actor, frame, _OLD.get(idx, 'neutral'))
    mp = actor.face_mat.node_tree.nodes['FaceMap']
    r, c = divmod(idx, 4)
    mp.inputs['Location'].default_value = (c * 0.25, (3 - r) * 0.25, 0)
    mp.inputs['Location'].keyframe_insert('default_value', frame=frame)
    fc = actor.face_mat.node_tree.animation_data.action.fcurves
    for f in fc:
        for k in f.keyframe_points:
            k.interpolation = 'CONSTANT'


# --------------------------------------------------------------------------- character
class Actor:
    pass


HAIR_STYLES = ('short', 'spiky', 'bowl', 'bun', 'cap', 'bald', 'swoop', 'pigtails')


def character(name, skin='#e8b48e', shirt='#3f7bd9', pants='#2d3142', shoes='#1f1f24',
              hair='#4a2f22', hair_style='short', scale=1.0, loc=(0, 0, 0), rot_z=0.0,
              sleeve=True, shirt2=None, extra=None, coll=None):
    """Original chunky blocky kid/adult. Returns Actor with pivots:
       root, hips, torso, neck, head, arm_l, arm_r, leg_l, leg_r"""
    A = Actor(); A.name = name
    S = lambda c: mat(f'{name}_{c}', hexcol(c), 0.6)
    m_skin, m_shirt, m_pants, m_shoe, m_hair = S(skin), S(shirt), S(pants), mat(f'{name}_shoe', hexcol(shoes), 0.45), mat(f'{name}_hair', hexcol(hair), 0.5)
    A.root = empty(f'{name}_root', loc, coll=coll); A.root.scale = (scale,) * 3
    A.root.rotation_euler[2] = math.radians(rot_z)
    A.hips = empty(f'{name}_hips', (0, 0, 0.9), A.root, coll)
    # legs (pivot at hip joint)
    A.leg_l = empty(f'{name}_leg_l', (0.215, 0, 0), A.hips, coll)
    A.leg_r = empty(f'{name}_leg_r', (-0.215, 0, 0), A.hips, coll)
    for leg, s in ((A.leg_l, 'l'), (A.leg_r, 'r')):
        box(f'{name}_thigh_{s}', (0.42, 0.44, 0.74), (0, 0, -0.37), m_pants, leg, 0.07, coll=coll)
        box(f'{name}_shoe_{s}', (0.44, 0.52, 0.2), (0, -0.03, -0.8), m_shoe, leg, 0.07, coll=coll)
    # torso
    A.torso = empty(f'{name}_torso', (0, 0, 0), A.hips, coll)
    box(f'{name}_body', (0.88, 0.46, 0.82), (0, 0, 0.41), m_shirt, A.torso, 0.09, coll=coll)
    if shirt2:  # chest stripe / overalls panel
        box(f'{name}_stripe', (0.89, 0.47, 0.16), (0, 0, 0.5), S(shirt2), A.torso, 0.05, coll=coll)
    # arms (pivot at shoulder)
    A.arm_l = empty(f'{name}_arm_l', (0.65, 0, 0.72), A.torso, coll)
    A.arm_r = empty(f'{name}_arm_r', (-0.65, 0, 0.72), A.torso, coll)
    for arm, s in ((A.arm_l, 'l'), (A.arm_r, 'r')):
        if sleeve:
            box(f'{name}_sleeve_{s}', (0.4, 0.42, 0.4), (0, 0, -0.12), m_shirt, arm, 0.07, coll=coll)
            box(f'{name}_hand_{s}', (0.36, 0.38, 0.5), (0, 0, -0.52), m_skin, arm, 0.08, coll=coll)
        else:
            box(f'{name}_hand_{s}', (0.38, 0.4, 0.8), (0, 0, -0.32), m_skin, arm, 0.08, coll=coll)
    # head
    A.neck = empty(f'{name}_neck', (0, 0, 0.84), A.torso, coll)
    A.head = empty(f'{name}_head', (0, 0, 0), A.neck, coll)
    hw, hd, hh = 0.78, 0.7, 0.7
    A.face_mat = face_material(f'{name}_facemat', hexcol(skin))
    box(f'{name}_skull', (hw, hd, hh), (0, 0, hh / 2 + 0.03), A.face_mat, A.head, 0.2, segs=6, coll=coll)
    set_face(A, 1, FACE['neutral'])
    # hair
    top = hh + 0.03
    hs = hair_style
    if hs in ('short', 'swoop', 'bowl', 'pigtails', 'bun'):
        box(f'{name}_hair_top', (hw + 0.06, hd + 0.06, 0.2), (0, 0.0, top - 0.02), m_hair, A.head, 0.08, coll=coll)
        box(f'{name}_hair_back', (hw + 0.06, 0.16, hh * 0.75), (0, hd / 2 + 0.02, top - hh * 0.37), m_hair, A.head, 0.07, coll=coll)
        box(f'{name}_hair_side_l', (0.1, hd * 0.7, 0.34), (hw / 2 + 0.03, 0.08, top - 0.2), m_hair, A.head, 0.04, coll=coll)
        box(f'{name}_hair_side_r', (0.1, hd * 0.7, 0.34), (-hw / 2 - 0.03, 0.08, top - 0.2), m_hair, A.head, 0.04, coll=coll)
    if hs == 'swoop':
        box(f'{name}_fringe', (hw * 0.75, 0.14, 0.16), (0.08, -hd / 2 - 0.02, top - 0.1), m_hair, A.head, 0.06, coll=coll, rot=(0, -12, 0))
    if hs == 'bowl':
        box(f'{name}_fringe', (hw + 0.07, 0.12, 0.2), (0, -hd / 2 - 0.02, top - 0.1), m_hair, A.head, 0.06, coll=coll)
    if hs == 'spiky':
        random.seed(hash(name) & 0xffff)
        for i in range(9):
            x = (i % 3 - 1) * 0.24; y = (i // 3 - 1) * 0.22
            box(f'{name}_spike{i}', (0.24, 0.24, 0.3), (x, y, top + 0.05), m_hair, A.head, 0.05, coll=coll,
                rot=(random.uniform(-20, 20), random.uniform(-20, 20), 45))
        box(f'{name}_hair_base', (hw + 0.04, hd + 0.04, 0.14), (0, 0, top - 0.04), m_hair, A.head, 0.06, coll=coll)
    if hs == 'bun':
        box(f'{name}_bun', (0.36, 0.36, 0.3), (0, 0.18, top + 0.18), m_hair, A.head, 0.14, coll=coll)
    if hs == 'pigtails':
        for s in (1, -1):
            box(f'{name}_tail{s}', (0.2, 0.2, 0.42), (s * (hw / 2 + 0.12), 0.12, top - 0.35), m_hair, A.head, 0.09, coll=coll)
    if hs == 'cap':
        box(f'{name}_cap', (hw + 0.08, hd + 0.08, 0.26), (0, 0, top + 0.02), m_hair, A.head, 0.1, coll=coll)
        box(f'{name}_brim', (hw * 0.9, 0.36, 0.06), (0, -hd / 2 - 0.12, top - 0.08), m_hair, A.head, 0.03, coll=coll)
    A.parts_mat = dict(skin=m_skin, shirt=m_shirt, pants=m_pants, hair=m_hair)
    A.top = top
    if extra:
        extra(A, coll)
    A.base_scale = scale
    return A


# --------------------------------------------------------------------------- animation
def key(o, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert('location', frame=frame)
    if rot is not None:
        o.rotation_euler = Euler([math.radians(a) for a in rot]); o.keyframe_insert('rotation_euler', frame=frame)
    if scale is not None:
        o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o.keyframe_insert('scale', frame=frame)


def pose(A, f, arm_l=(0, 0, 0), arm_r=(0, 0, 0), leg_l=(0, 0, 0), leg_r=(0, 0, 0), head=(0, 0, 0), torso=(0, 0, 0), hip_z=0.0, hip_x=0.0):
    key(A.arm_l, f, rot=arm_l); key(A.arm_r, f, rot=arm_r)
    key(A.leg_l, f, rot=leg_l); key(A.leg_r, f, rot=leg_r)
    key(A.head, f, rot=head); key(A.torso, f, rot=torso)
    key(A.hips, f, loc=(hip_x, 0, getattr(A, 'hips_z', 0.9) + hip_z))


def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def lerp(a, b, t):
    if hasattr(a, '__len__'):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def noise1(t, seed=0):
    """smooth pseudo noise in [-1,1]"""
    return (math.sin(t * 1.7 + seed * 3.1) * 0.5 + math.sin(t * 2.9 + seed * 1.3) * 0.3 + math.sin(t * 5.3 + seed * 0.7) * 0.2)


def animate(A, f0, f1, fn, step=1):
    """fn(A, f, t_seconds_from_f0) -> dict of pose kwargs (+ optional root_loc, root_rot_z, root_scale)"""
    for f in range(f0, f1 + 1, step):
        t = (f - f0) / FPS
        p = fn(A, f, t)
        rl = p.pop('root_loc', None); rz = p.pop('root_rot_z', None); rs = p.pop('root_scale', None)
        pose(A, f, **p)
        if rl is not None:
            key(A.root, f, loc=rl)
        if rz is not None:
            A.root.rotation_euler[2] = math.radians(rz); A.root.keyframe_insert('rotation_euler', index=2, frame=f)
        if rs is not None:
            key(A.root, f, scale=rs)


# ---- motion recipes (return pose dicts). phase offsets keep crowds from moving in sync
def idle(t, ph=0.0, energy=1.0):
    b = math.sin((t + ph) * 2.2)
    return dict(arm_l=(noise1(t, ph) * 4 * energy, 0, 4 + b * 2), arm_r=(noise1(t, ph + 5) * 4 * energy, 0, -4 - b * 2),
                head=(noise1(t * 0.7, ph + 2) * 5 * energy, 0, noise1(t * 0.5, ph + 9) * 12 * energy),
                torso=(b * 1.5, 0, noise1(t * 0.4, ph) * 4), hip_z=b * 0.012)


def walk(t, speed=1.0, ph=0.0, stride=32, bounce=0.06):
    w = (t + ph) * 2 * math.pi * 1.6 * speed
    s = math.sin(w)
    return dict(leg_l=(s * stride, 0, 0), leg_r=(-s * stride, 0, 0),
                arm_l=(-s * stride * 0.9, 0, 5), arm_r=(s * stride * 0.9, 0, -5),
                torso=(4 * speed, 0, s * 6), head=(-3, 0, -s * 4), hip_z=abs(math.cos(w)) * bounce)


def run(t, ph=0.0):
    p = walk(t, 1.9, ph, stride=55, bounce=0.14)
    p['torso'] = (14, 0, p['torso'][2]); p['arm_l'] = (p['arm_l'][0], 0, 12); p['arm_r'] = (p['arm_r'][0], 0, -12)
    return p


def talk_gesture(t, ph=0.0, big=1.0):
    """idle + emphatic arm beats"""
    p = idle(t, ph)
    beat = max(0, math.sin((t + ph) * 3.3)) ** 2
    p['arm_r'] = (-35 * beat * big - 10, 0, -10 - 15 * beat * big)
    p['arm_l'] = (-10 * beat * big, 0, 8)
    p['head'] = (p['head'][0] + beat * 6, 0, p['head'][2])
    return p


def talk_faces(A, f0, f1, base='neutral', rate=0.13, seed=0):
    """flap mouth between base and its talk cell, with blinks"""
    rnd = random.Random(seed)
    b = FACE[base]; t = TALK_OF.get(b, 1)
    f = f0; open_ = True
    while f < f1:
        set_face(A, f, t if open_ else b)
        f += max(2, int(rate * FPS * rnd.uniform(0.6, 1.4))); open_ = not open_
    set_face(A, f1, b)


def blinks(A, f0, f1, base='neutral', every=2.8, seed=0):
    rnd = random.Random(seed + 7)
    f = f0 + int(rnd.uniform(0.5, every) * FPS)
    set_face(A, f0, FACE[base])
    while f < f1 - 4:
        set_face(A, f, FACE['blink']); set_face(A, f + 3, FACE[base])
        f += int(rnd.uniform(every * 0.6, every * 1.4) * FPS)


# --------------------------------------------------------------------------- camera
def camera(lens=35, fstop=2.8, focus=None, name='Cam', sensor=36):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = sensor
    c.clip_start, c.clip_end = 0.05, 2000
    o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o)
    bpy.context.scene.camera = o
    if fstop:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop
        if focus is not None:
            if isinstance(focus, bpy.types.Object):
                c.dof.focus_object = focus
            else:
                c.dof.focus_distance = focus
    return o


def look_at(cam, target, roll=0.0):
    d = Vector(target) - cam.location
    q = d.to_track_quat('-Z', 'Y')
    e = q.to_euler(); e.rotate_axis('Z', math.radians(roll)) if roll else None
    cam.rotation_euler = e


def cam_path(cam, f0, f1, p0, p1, t0, t1, lens0=None, lens1=None, shake=0.0, roll0=0.0, roll1=0.0, curve=ease, step=1):
    """move camera from p0->p1 while aiming t0->t1. shake = handheld amplitude in degrees."""
    for f in range(f0, f1 + 1, step):
        u = curve((f - f0) / max(1, f1 - f0))
        cam.location = Vector(lerp(p0, p1, u))
        tgt = Vector(lerp(t0, t1, u))
        look_at(cam, tgt, lerp(roll0, roll1, u))
        if shake:
            tt = f / FPS
            cam.rotation_euler.x += math.radians(noise1(tt * 1.3, 1) * shake)
            cam.rotation_euler.z += math.radians(noise1(tt * 1.1, 4) * shake)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        if lens0 is not None:
            cam.data.lens = lerp(lens0, lens1 if lens1 is not None else lens0, u)
            cam.data.keyframe_insert('lens', frame=f)


def render_still(path, frame=1):
    sc = bpy.context.scene; sc.frame_set(frame)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_anim(dirpath, f0, f1):
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = f0, f1
    os.makedirs(dirpath, exist_ok=True)
    sc.render.filepath = os.path.join(dirpath, '')
    bpy.ops.render.render(animation=True)


# --------------------------------------------------------------------------- goopie-style VFX
ARTEGRA = "title"   # logical display font (see FONT_ALIASES / RSS_TITLE_FONT)


def float_text(name, text, loc, f0, f1, color='#38e05a', size=0.35, rise=0.8, face_cam=None):
    """Bold 3D label with a dark rim that pops in, floats up and fades (shrinks) out.
    Bevel / extrude / outline scale with `size` so small labels stay crisp (fixed sizes used to fill the letters in)."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = size * 0.06; cu.bevel_depth = size * 0.012
    cu.space_character = 1.06
    cu.font = load_font(ARTEGRA)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(name + '_m', hexcol(color), 0.35, emit=0.35))
    # rim: same text, slightly fattened, dark, just BEHIND the letters (local -Z points away from the camera)
    cu2 = cu.copy(); cu2.offset = size * 0.045; cu2.extrude = size * 0.03; cu2.bevel_depth = 0.0
    o2 = bpy.data.objects.new(name + '_ol', cu2); bpy.context.collection.objects.link(o2)
    o2.data.materials.clear(); o2.data.materials.append(mat('outline', hexcol('#0b0b10'), 0.6))
    o2.parent = o; o2.location = (0, 0, -size * 0.09)
    o.location = loc; o.rotation_euler = (math.radians(90), 0, 0)
    if face_cam is not None:
        c = o.constraints.new('TRACK_TO'); c.target = face_cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    x, y, z = loc
    key(o, f0 - 1, scale=0.001, loc=(x, y, z))
    key(o, f0 + 4, scale=1.25, loc=(x, y, z + rise * 0.15))
    key(o, f0 + 8, scale=1.0, loc=(x, y, z + rise * 0.25))
    key(o, f1 - 5, scale=1.0, loc=(x, y, z + rise * 0.9))
    key(o, f1, scale=0.001, loc=(x, y, z + rise))
    return o


def sparkle_burst(name, center, f0, n=10, radius=1.0, color='#fff6b0', seed=0, size=1.0):
    """4-point star sparkles that pop out radially and twinkle away."""
    rnd = random.Random(seed)
    m = mat('sparkle', hexcol(color), 0.2, emit=6.0)
    cx, cy, cz = center
    for i in range(n):
        me = bpy.data.meshes.new(f'{name}{i}')
        pts = []
        for k in range(8):
            a = k / 8 * math.tau; r = (0.22 if k % 2 == 0 else 0.05) * size
            pts.append((math.cos(a) * r, 0, math.sin(a) * r))
        me.from_pydata([(0, 0, 0)] + pts, [], [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)]); me.materials.append(m)
        o = bpy.data.objects.new(f'{name}{i}', me); bpy.context.collection.objects.link(o)
        a = rnd.uniform(0, math.tau); e = rnd.uniform(-0.6, 0.9)
        d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e) * 0.5, math.sin(e))
        s0 = rnd.uniform(0.6, 1.3); t0 = f0 + rnd.randint(0, 3)
        key(o, t0 - 1, scale=0.001, loc=(cx, cy, cz))
        key(o, t0 + 5, scale=s0, loc=(cx + d[0] * radius, cy + d[1] * radius, cz + d[2] * radius))
        key(o, t0 + 14, scale=0.001, loc=(cx + d[0] * radius * 1.3, cy + d[1] * radius * 1.3, cz + d[2] * radius * 1.3))
        o.rotation_euler = (0, rnd.uniform(0, 1), 0)
    return


def pop_scale(t_since, s_to, s_from=1.0, k=8.0, w=36.0):
    """springy squash-stretch scale (x,y,z) for a shrink/grow pop"""
    s = s_to + (s_from - s_to) * math.exp(-t_since * k) * math.cos(t_since * w)
    sq = 1 + 0.14 * math.exp(-t_since * 7) * math.sin(t_since * w)
    return (s / math.sqrt(sq), s / math.sqrt(sq), s * sq)


# --------------------------------------------------------------------------- layered faces (eyes sheet + mouth sheet)
EYES = ['normal', 'wide', 'half', 'closed', 'happy', 'squint', 'side_l', 'side_r',
        'terror', 'worried', 'angry', 'scared', 'wink', 'up', 'down', 'cry']
MOUTHS = ['flat', 'smile', 'open_smile', 'laugh', 'frown', 'o', 'talk', 'talk_wide',
          'grimace', 'grimace_wide', 'scream', 'smirk', 'wavy', 'yawn', 'grin', 'ah']
EXPR = {
    'neutral': ('normal', 'smile'), 'serious': ('normal', 'flat'), 'talk': ('normal', 'talk'), 'happy': ('happy', 'smile'),
    'happy_talk': ('happy', 'open_smile'), 'joy': ('happy', 'laugh'), 'grin': ('happy', 'grin'), 'shocked': ('wide', 'o'),
    'gasp': ('wide', 'o'), 'shock': ('wide', 'wavy'), 'terror': ('terror', 'scream'), 'scream': ('scared', 'scream'),
    'sad': ('worried', 'frown'), 'sad_talk': ('worried', 'talk'), 'worried': ('worried', 'wavy'), 'angry': ('angry', 'frown'),
    'angry_talk': ('angry', 'talk_wide'), 'furious': ('angry', 'scream'), 'smug': ('half', 'smirk'), 'bored': ('half', 'flat'),
    'scared': ('scared', 'wavy'), 'scared_talk': ('scared', 'talk'), 'blink': ('closed', 'smile'), 'determined': ('angry', 'flat'),
    'det_talk': ('angry', 'talk'), 'sus': ('squint', 'wavy'), 'side_l': ('side_l', 'frown'), 'side_r': ('side_r', 'frown'),
    'wink': ('wink', 'smirk'), 'cry': ('cry', 'wavy'), 'relief': ('closed', 'smile'), 'confused': ('squint', 'o'),
    'lookup': ('up', 'o'), 'lookdown': ('down', 'frown'), 'panic': ('terror', 'scream'), 'sleepy': ('half', 'wavy'),
    'laugh': ('happy', 'laugh'), 'proud': ('half', 'grin'),
}
_OLD = {v: k for k, v in FACE.items()}          # old single-sheet index -> expression name
_LAYER_IMGS = {}


def _img(name):
    if name not in _LAYER_IMGS:
        _LAYER_IMGS[name] = bpy.data.images.load(os.path.join(TEX, name))
    return _LAYER_IMGS[name]


def face_material_layered(name, skin_rgb, kind='kid', fw=1.0, fh=0.95, zc=-0.02):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Specular IOR Level'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); L(sep.outputs['X'], comb.inputs['X']); L(sep.outputs['Z'], comb.inputs['Y'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.data_type = 'FLOAT_VECTOR'; mr.clamp = True
    mr.inputs[7].default_value = (-fw / 2, zc - fh / 2, 0); mr.inputs[8].default_value = (fw / 2, zc + fh / 2, 1)
    mr.inputs[9].default_value = (0.002, 0.002, 0); mr.inputs[10].default_value = (0.998, 0.998, 1)
    L(comb.outputs[0], mr.inputs[6])
    nsep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'], nsep.inputs[0])
    front = nt.nodes.new('ShaderNodeMapRange'); front.clamp = True
    front.inputs['From Min'].default_value = -0.35; front.inputs['From Max'].default_value = -0.6
    L(nsep.outputs['Y'], front.inputs['Value'])
    col = None
    base = nt.nodes.new('ShaderNodeRGB'); base.outputs[0].default_value = (*skin_rgb, 1); col = base.outputs[0]
    for layer in ('mouth', 'eyes'):
        mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'EyeMap' if layer == 'eyes' else 'MouthMap'
        mp.inputs['Scale'].default_value = (0.25, 0.25, 1); L(mr.outputs[1], mp.inputs['Vector'])
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = _img(f'{kind}_{layer}.png'); tx.interpolation = 'Cubic'; tx.extension = 'EXTEND'
        L(mp.outputs['Vector'], tx.inputs['Vector'])
        fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
        L(tx.outputs['Alpha'], fac.inputs[0]); L(front.outputs['Result'], fac.inputs[1])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        L(fac.outputs[0], mix.inputs[0]); L(col, mix.inputs[6]); L(tx.outputs['Color'], mix.inputs[7])
        col = mix.outputs[2]
    L(col, b.inputs['Base Color'])
    return m


def _key_cell(mat_, node, idx, frame):
    mp = mat_.node_tree.nodes[node]; r, c = divmod(idx, 4)
    mp.inputs['Location'].default_value = (c * 0.25, (3 - r) * 0.25, 0)
    mp.inputs['Location'].keyframe_insert('default_value', frame=frame)
    for fc in mat_.node_tree.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


def set_eyes(A, frame, name):
    _key_cell(A.face_mat, 'EyeMap', EYES.index(name), frame); A._eyes = name


def set_mouth(A, frame, name):
    _key_cell(A.face_mat, 'MouthMap', MOUTHS.index(name), frame); A._mouth = name


ADULT_CALM = {'neutral', 'serious', 'talk'}      # adults: relaxed half-lidded eyes instead of the wide 'normal' (was startled)


def expr_parts(A, expr):
    e, m = EXPR[expr]
    if e == 'normal' and expr in ADULT_CALM and getattr(A, 'face_kind', 'kid') == 'adult':
        e = 'half'
    return e, m


def set_expr(A, frame, expr):
    e, m = expr_parts(A, expr); set_eyes(A, frame, e); set_mouth(A, frame, m); A._expr = expr
    if not hasattr(A, '_expr_track'):
        A._expr_track = []
    A._expr_track.append((frame, expr))


def expr_at(A, frame, default='neutral'):
    """the expression actually active at `frame` (latest set_expr at or before it), not just the last one set"""
    best = None
    for f, e in getattr(A, '_expr_track', []):
        if f <= frame and (best is None or f >= best[0]):
            best = (f, e)
    return best[1] if best else getattr(A, '_expr', default)
