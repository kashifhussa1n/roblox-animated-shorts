"""Acting layer v2: springy pose pops (overshoot + settle) over a breathing idle, gesture overlays
(nod, shake, jump, tremble, bounce) and per-word lip flaps. Works on any rig/classic Actor."""
import math
from rig import FPS, animate, idle, walk, set_expr, set_mouth, EXPR, lerp, expr_at, expr_parts

JOINTS = ('arm_l', 'arm_r', 'leg_l', 'leg_r', 'head', 'torso')
REST = dict(arm_l=(-4, 0, 6), arm_r=(-4, 0, -6), leg_l=(0, 0, 0), leg_r=(0, 0, 0), head=(0, 0, 0), torso=(0, 0, 0))
POSES = {
    'rest': {},
    'shock': dict(arm_l=(-150, 0, 38), arm_r=(-150, 0, -38), head=(-12, 0, 0), torso=(-10, 0, 0)),
    'hands_head': dict(arm_l=(-175, 0, -35), arm_r=(-175, 0, 35), head=(8, 0, 0)),
    'point': dict(arm_r=(-92, 0, -4), head=(0, 0, -8), torso=(4, 0, -6)),
    'point_l': dict(arm_l=(-92, 0, 4), head=(0, 0, 8), torso=(4, 0, 6)),
    'recoil': dict(torso=(-16, 0, 0), arm_l=(-65, 0, 45), arm_r=(-65, 0, -45), head=(-14, 0, 0)),
    'slump': dict(torso=(20, 0, 0), head=(26, 0, 0), arm_l=(6, 0, 3), arm_r=(6, 0, -3)),
    'cheer': dict(arm_l=(-172, 0, 25), arm_r=(-172, 0, -25), head=(-16, 0, 0), torso=(-6, 0, 0)),
    'shrug': dict(arm_l=(-35, 0, 55), arm_r=(-35, 0, -55), head=(0, 0, 14)),
    'facepalm': dict(arm_r=(-150, 0, 28), head=(22, 0, 0), torso=(8, 0, 0)),
    'lean_in': dict(torso=(16, 0, 0), head=(6, 0, 0), arm_l=(-30, 0, 20), arm_r=(-30, 0, -20)),
    'cross_arms': dict(arm_l=(-82, 0, -58), arm_r=(-76, 0, 58), head=(-4, 0, 0)),
    'wave': dict(arm_r=(-165, 0, -32)),
    'think': dict(arm_r=(-125, 0, 32), head=(10, 0, 14)),
    'present': dict(arm_l=(-62, 0, 32), arm_r=(-62, 0, -32), torso=(-4, 0, 0)),
    'sad': dict(torso=(12, 0, 0), head=(22, 0, 0), arm_l=(2, 0, 3), arm_r=(2, 0, -3)),
    'look_up': dict(head=(-32, 0, 0)),
    'look_down': dict(head=(30, 0, 0)),
    'sing': dict(arm_l=(-40, 0, 40), arm_r=(-40, 0, -40), head=(-14, 0, 0)),
    'laugh': dict(torso=(14, 0, 0), arm_l=(-30, 0, 15), arm_r=(-60, 0, -15), head=(-10, 0, 0)),
    'reach_up': dict(arm_r=(-175, 0, -8), head=(-30, 0, 0)),
    'push': dict(arm_l=(-85, 0, 8), arm_r=(-85, 0, -8), torso=(18, 0, 0)),
    'hug_self': dict(arm_l=(-80, 0, 70), arm_r=(-80, 0, -70), torso=(10, 0, 0)),
    'proud': dict(torso=(-8, 0, 0), head=(-10, 0, 0), arm_l=(-10, 0, 20), arm_r=(-10, 0, -20)),
}
OVERLAYS = ('nod', 'shake', 'jump', 'tremble', 'bounce', 'stomp')


def _pose(name_or_dict):
    p = dict(REST)
    p.update(POSES[name_or_dict] if isinstance(name_or_dict, str) else name_or_dict)
    return p


def spring(u, k=10.0, w=19.0):
    """1 at u=0 decaying with overshoot to 0 (multiply the old-minus-new gap)"""
    return math.exp(-k * u) * math.cos(w * u) if u >= 0 else 1.0


def perform(A, f0, f1, beats=(), ph=0.0, energy=1.0, path=None, walk_speed=1.0, rot=None, base=None):
    """beats: list of (frame, pose, expr=None). pose may also be an overlay name (nod/shake/jump/tremble/bounce/stomp).
    path=(a, b) walks the root from a to b over the range (legs swing, upper body still poses)."""
    poses = sorted([b for b in beats if (b[1] not in OVERLAYS)], key=lambda b: b[0])
    overs = sorted([b for b in beats if (b[1] in OVERLAYS)], key=lambda b: b[0])
    for b in beats:
        if len(b) > 2 and b[2]:
            set_expr(A, b[0], b[2])
    start = _pose(base or 'rest')

    def fn(A_, f, t):
        prev, cur, fb = start, start, f0
        for b in poses:
            if b[0] <= f:
                prev, cur, fb = cur, _pose(b[1]), b[0]
        u = (f - fb) / FPS
        g = spring(u) if fb > f0 or poses and poses[0][0] <= f0 else 0.0
        out = {}
        for j in JOINTS:
            out[j] = tuple(c + (p - c) * g for c, p in zip(cur[j], prev[j]))
        idl = idle(t, ph, energy)
        for j in ('arm_l', 'arm_r', 'head', 'torso'):
            out[j] = tuple(a + b * 0.6 for a, b in zip(out[j], idl[j]))
        out['hip_z'] = idl['hip_z']
        if path:
            wk = walk(t, walk_speed, ph)
            out['leg_l'], out['leg_r'] = wk['leg_l'], wk['leg_r']
            out['hip_z'] = wk['hip_z']
            if not any(b[0] <= f for b in poses):
                out['arm_l'], out['arm_r'] = wk['arm_l'], wk['arm_r']
            uu = (f - f0) / max(1, f1 - f0)
            out['root_loc'] = lerp(path[0], path[1], uu)
        if rot is not None:
            out['root_rot_z'] = rot
        for b in overs:
            d = (f - b[0]) / FPS
            if not (0 <= d <= 0.7):
                continue
            kind = b[1]
            if kind == 'nod':
                out['head'] = (out['head'][0] + 14 * math.sin(d * 22) * math.exp(-d * 4), out['head'][1], out['head'][2])
            elif kind == 'shake':
                out['head'] = (out['head'][0], out['head'][1], out['head'][2] + 22 * math.sin(d * 24) * math.exp(-d * 4))
            elif kind == 'tremble':
                out['torso'] = (out['torso'][0], out['torso'][1], out['torso'][2] + 4 * math.sin(d * 70))
                out['head'] = (out['head'][0] + 3 * math.sin(d * 63), out['head'][1], out['head'][2])
            elif kind in ('jump', 'bounce', 'stomp'):
                hgt = {'jump': 0.55, 'bounce': 0.18, 'stomp': 0.08}[kind]; dur = {'jump': 0.45, 'bounce': 0.25, 'stomp': 0.2}[kind]
                if d <= dur:
                    x = d / dur; out['hip_z'] += hgt * 4 * x * (1 - x)
                    tuck = 35 * math.sin(math.pi * x) if kind == 'jump' else 0
                    out['leg_l'] = (out['leg_l'][0] - tuck, 0, 0); out['leg_r'] = (out['leg_r'][0] - tuck, 0, 0)
        return out
    animate(A, f0, f1, fn)


def lipsync(A, words, f0, f1, rest=None, wide_every=3, shapes=('talk', 'talk_wide')):
    """flap the mouth on each spoken word inside [f0, f1]; words = [{'s','e'} seconds]"""
    # rest mouth between words = the mouth of the expression active at THAT frame (bug fix: it used the last-set one)
    def rest_at(f):
        return rest or expr_parts(A, expr_at(A, f))[1]
    k = 0
    for w in words:
        a = int(round(w['s'] * FPS)) + 1; b = int(round(w['e'] * FPS)) + 1
        if b < f0 or a > f1:
            continue
        a = max(a, f0); b = min(max(b, a + 3), f1)
        shape = shapes[1] if (k % wide_every == wide_every - 1 or (b - a) > 9) else shapes[0]
        set_mouth(A, a, shape)
        if b - a > 8:                                  # long word: close and reopen once
            set_mouth(A, a + (b - a) // 2, 'flat'); set_mouth(A, a + (b - a) // 2 + 2, shapes[0])
        set_mouth(A, b, rest_at(b)); k += 1
