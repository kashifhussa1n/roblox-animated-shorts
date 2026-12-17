"""Global colour/lighting look for the Roblox films. apply(scene) runs right before rendering, after every set,
light and character exists. Owned by the lighting pass (warmer look requested 2026-11-27).

Goal: "late-morning golden sunlight" - a bit warmer, still bright, clean and colourful (never orange/muddy).
Everything is looked up by type/name and skipped if missing; apply() never raises."""
import os
import bpy

# ---- tunables -------------------------------------------------------------------------------------------
SUN_COLOR = (1.0, 0.90, 0.75)          # was ~(1.0, 0.95, 0.86): golden late-morning sun
SUN_ENERGY_MUL = 1.05                  # tiny lift so the warmer (slightly darker) colour stays as bright
AMBIENT_TINT = (1.07, 1.0, 0.90)       # world fill light (was cool #cfe3ff) -> near-neutral, faintly warm
HORIZON_TINT = (1.06, 1.0, 0.92)       # sky gradient horizon only; zenith stays clean blue
INTERIOR = {                           # day interiors / practicals: name prefix -> new colour
    'clsLight': (1.0, 0.91, 0.78),     # classroom ceiling panel (was 1, .96, .88)
}
KEEP = ('frLight',)                    # fridge interior stays cool white for contrast
GRADE_GAIN = (1.025, 1.0, 0.95)        # compositor Color Balance (lift/gamma/gain): gentle warm white balance
GRADE_GAMMA = (1.01, 1.0, 0.985)
NIGHT_KEYS = ('kLamp',)                # a set lit by one of these is a NIGHT interior: the camera near it gets no
NIGHT_RADIUS = 60.0                    # extra world/grade warmth (the kitchen is already warm: lamp vs blue window)


def _mul(c, t):
    return tuple(min(1.0, max(0.0, c[i] * t[i])) for i in range(3))


def _safe(fn, *a):
    try:
        fn(*a)
    except Exception as e:  # never crash the film render
        print('[look] skipped', getattr(fn, '__name__', fn), '->', e)


def _lights(scene):
    for o in scene.objects:
        if o.type != 'LIGHT' or not o.data:
            continue
        d = o.data
        if any(o.name.startswith(k) or d.name.startswith(k) for k in KEEP):
            continue
        if d.type == 'SUN':
            d.color = SUN_COLOR
            d.energy = d.energy * SUN_ENERGY_MUL
            continue
        for k, col in INTERIOR.items():
            if o.name.startswith(k) or d.name.startswith(k):
                d.color = col


def _night_spans(scene):
    """Frame spans (inclusive) where the camera is at a night set, from the camera's x-location fcurve."""
    cam = scene.camera
    xs = [o.matrix_world.translation.x for o in scene.objects
          if o.type == 'LIGHT' and any(o.name.startswith(k) for k in NIGHT_KEYS)]
    if not cam or not xs or not cam.animation_data or not cam.animation_data.action:
        return []
    fc = next((c for c in cam.animation_data.action.fcurves if c.data_path == 'location' and c.array_index == 0), None)
    if not fc or not fc.keyframe_points:
        return []
    f0 = int(min(scene.frame_start, fc.keyframe_points[0].co.x)); f1 = int(max(scene.frame_end, fc.keyframe_points[-1].co.x))
    spans, cur = [], None
    for f in range(f0, f1 + 1):
        night = any(abs(fc.evaluate(f) - x) < NIGHT_RADIUS for x in xs)
        if night and cur is None:
            cur = f
        elif not night and cur is not None:
            spans.append((cur, f - 1)); cur = None
    if cur is not None:
        spans.append((cur, f1))
    return spans


def _fcurves(idb):
    """FCurves animating this ID (Blender 4.4+ slotted actions: only this ID's slot; legacy fallback)."""
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act, slot = ad.action, getattr(ad, 'action_slot', None)
    if slot is not None and hasattr(act, 'layers'):
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot) if hasattr(strip, 'channelbag') else None
                if bag:
                    out.extend(bag.fcurves)
        return out
    return list(act.fcurves)


def _key_steps(owner, prop, day, night, spans):
    """Constant-interpolated keys: `day` value everywhere, `night` value inside spans."""
    setattr(owner, prop, day); owner.keyframe_insert(prop, frame=-10000)
    for a, b in spans:
        setattr(owner, prop, night); owner.keyframe_insert(prop, frame=a)
        setattr(owner, prop, day); owner.keyframe_insert(prop, frame=b + 1)
    path = owner.path_from_id(prop)
    for fc in _fcurves(owner.id_data):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'


def _world(scene, spans):
    w = scene.world
    if not w or not w.use_nodes or not w.node_tree:
        return
    for n in w.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeBackground' and not n.inputs[0].is_linked:
            c = tuple(n.inputs[0].default_value)           # the ambient (non-camera) fill
            warm = (*_mul(c, AMBIENT_TINT), 1.0)
            if spans:
                _key_steps(n.inputs[0], 'default_value', warm, c, spans)
            else:
                n.inputs[0].default_value = warm
        elif n.bl_idname == 'ShaderNodeValToRGB':
            els = n.color_ramp.elements
            c0 = els[0].color
            if len(els) >= 2 and c0[2] > c0[0] + 0.05:     # the blue sky gradient (not the b/w cloud ramp)
                els[0].color = (*_mul(c0, HORIZON_TINT), 1.0)


def _grade(scene, spans):
    if not scene.use_nodes or not scene.node_tree:
        return
    nt = scene.node_tree
    if nt.nodes.get('LookWarm'):
        return
    comp = next((n for n in nt.nodes if n.bl_idname == 'CompositorNodeComposite'), None)
    if not comp or not comp.inputs['Image'].is_linked:
        return
    lk = comp.inputs['Image'].links[0]
    src = lk.from_socket
    cb = nt.nodes.new('CompositorNodeColorBalance'); cb.name = cb.label = 'LookWarm'
    cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.gain = GRADE_GAIN
    cb.gamma = GRADE_GAMMA
    nt.links.remove(lk)
    nt.links.new(src, cb.inputs['Image'])
    nt.links.new(cb.outputs['Image'], comp.inputs['Image'])
    if spans:
        _key_steps(cb.inputs['Fac'], 'default_value', 1.0, 0.0, spans)
    for n in nt.nodes:                                       # keep any viewer showing the graded image too
        if n.bl_idname == 'CompositorNodeViewer' and n.inputs['Image'].is_linked \
                and n.inputs['Image'].links[0].from_socket == src:
            nt.links.new(cb.outputs['Image'], n.inputs['Image'])


def apply(scene):
    if scene is None or os.environ.get('LOOK_OFF'):         # LOOK_OFF=1 -> untouched A/B "before" renders
        return
    spans = []
    try:
        spans = _night_spans(scene)
    except Exception as e:
        print('[look] night detection skipped ->', e)
    _safe(_lights, scene)
    _safe(_world, scene, spans)
    _safe(_grade, scene, spans)
    print('[look] warm look applied; night (kitchen) spans kept neutral:', spans)
