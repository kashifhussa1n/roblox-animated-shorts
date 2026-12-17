"""Extra outfit / prop layers for the v5 roster (inspired by the user's reference roster posters).
Each function returns a layer f(A) like the ones in classic.py. Coordinates:
  torso-local: box spans z 0..2U, front face y = -U/2;  arm-local: hand at z ~ -0.66, front y ~ -0.24;
  head-local: skull radius A.hr (0.29), base z 0.02, top A.top (0.56), front y = -A.hr."""
import math
from rig import box, sphere, cylinder, mat, hexcol, load_font
from classic import U, M, cone, torus, headphones, shirt_text, hood_up

METAL = '#c9ccd4'


def neck_headphones(color='#1c1c22', pad='#3a3a44'):
    def f(A):
        m = M(f'{A.name}_nhp', color, 0.35)
        torus(f'{A.name}_nhpband', 0.2, 0.03, (0, 0.02, 2 * U + 0.03), (0, 0, 0), m, A.torso, seg=32)
        for s in (1, -1):
            cylinder(f'{A.name}_nhpcup{s}', 0.085, 0.07, (s * 0.2, -0.04, 2 * U + 0.01), m, A.torso, verts=24, bevel=0.02, rot=(0, 90, 0))
            cylinder(f'{A.name}_nhppad{s}', 0.07, 0.03, (s * 0.165, -0.04, 2 * U + 0.01), M('nhppad', pad, 0.7), A.torso, verts=24, bevel=0.01, rot=(0, 90, 0))
    return f


def silver_chains(neck=True, hip=True, color=METAL):
    def f(A):
        m = M(f'{A.name}_chain', color, 0.25, metal=0.9)
        if neck:
            torus(f'{A.name}_nchain', 0.19, 0.014, (0, -0.07, 2 * U - 0.06), (-28, 0, 0), m, A.torso, seg=40)
        if hip:
            for i in range(11):
                t = i / 10
                x = 0.1 + 0.32 * t; z = 0.04 - 0.26 * math.sin(math.pi * t)
                sphere(f'{A.name}_hch{i}', 0.022, (x * A.tw / (2 * U), -U / 2 - 0.03, z), m, A.torso)
    return f


def cat_headphones(color='#ffb3d1', inner='#ffffff'):
    def f(A):
        headphones(color, inner)(A)
        for s in (1, -1):
            cone(f'{A.name}_catear{s}', 0.1, 0.17, (s * 0.17, 0.0, A.top + 0.06), (0, s * -18, 0), M(f'{A.name}_cat', color, 0.4), A.head, verts=16)
            cone(f'{A.name}_catin{s}', 0.055, 0.1, (s * 0.17, -0.045, A.top + 0.05), (0, s * -18, 0), M('catin', inner, 0.5), A.head, verts=12)
    return f


def sash(c1='#ffffff', c2='#d6362f', c3='#2b4fb0'):
    def f(A):
        for k, (dx, col, w) in enumerate(((0, c1, 0.14), (-0.06, c3, 0.045), (0.06, c2, 0.045))):
            box(f'{A.name}_sash{k}', (w, 0.02, 1.05), (dx, -U / 2 - 0.012 - k * 0.002, U + 0.02), M(f'sash{col}', col, 0.5), A.torso, 0.004, rot=(0, 38, 0))
    return f


def jersey(num='23', color='#ffffff'):
    return shirt_text([(num, color)], x=-0.2 if len(num) > 1 else -0.1, z0=U + 0.12, size=0.42)


def star_print(color='#f4f4f6', size=0.55):
    return shirt_text([('\u2605', color)], x=-0.22, z0=U + 0.12, size=size, font='symbol')


def word_print(word, color='#f4f4f6', size=0.26):
    return shirt_text([(word, color)], x=-0.075 * len(word), z0=U - 0.12, size=size)


def frog_hood(color='#5fcf4f'):
    def f(A):
        hood_up(color)(A)
        for s in (1, -1):
            sphere(f'{A.name}_frogeye{s}', 0.1, (s * 0.14, -0.1, A.top + 0.06), M('frogw', '#ffffff', 0.4), A.head)
            sphere(f'{A.name}_frogpup{s}', 0.045, (s * 0.14, -0.19, A.top + 0.08), M('frogb', '#16161b', 0.3), A.head)
    return f


def stethoscope(color='#3a3f4a'):
    def f(A):
        m = M('steth', color, 0.35)
        torus(f'{A.name}_steth', 0.17, 0.016, (0, -0.06, 2 * U - 0.05), (-25, 0, 0), m, A.torso, seg=32)
        cylinder(f'{A.name}_stethd', 0.05, 0.025, (0.11, -U / 2 - 0.02, U + 0.2), M('stethd', METAL, 0.2, metal=0.9), A.torso, verts=20, bevel=0.005, rot=(90, 0, 0))
    return f


def pearls(color='#f6f1e6'):
    def f(A):
        m = M('pearl', color, 0.15)
        for i in range(15):
            a = math.pi * (0.1 + 0.8 * i / 14)
            sphere(f'{A.name}_pearl{i}', 0.022, (0.17 * math.cos(a), -0.13 * math.sin(a) - 0.04, 2 * U - 0.03 - 0.05 * math.sin(a)), m, A.torso)
    return f


def handbag(color='#f1ede4', arm='l'):
    def f(A):
        a = A.arm_l if arm == 'l' else A.arm_r
        box(f'{A.name}_bag', (0.12, 0.28, 0.2), (0.0, -0.02, -0.86), M(f'{A.name}_bagc', color, 0.45), a, 0.02)
        torus(f'{A.name}_bagh', 0.08, 0.012, (0, -0.02, -0.74), (0, 90, 0), M('bagh', '#8a6a3a', 0.4), a, seg=20)
    return f


def book(color='#2b5fb0', arm='l'):
    def f(A):
        a = A.arm_l if arm == 'l' else A.arm_r
        box(f'{A.name}_book', (0.08, 0.3, 0.38), (0.0, -0.16, -0.62), M(f'book{color}', color, 0.5), a, 0.01)
        box(f'{A.name}_pages', (0.085, 0.28, 0.35), (0.0, -0.165, -0.62), M('pages', '#f4efe2', 0.7), a, 0.005)
    return f


def basketball(arm='l'):
    def f(A):
        a = A.arm_l if arm == 'l' else A.arm_r
        sphere(f'{A.name}_ball', 0.17, (0, -0.24, -0.78), M('ball', '#e0701e', 0.6), a)
        torus(f'{A.name}_balll', 0.172, 0.008, (0, -0.24, -0.78), (0, 90, 0), M('balll', '#2a1a10', 0.6), a, seg=32)
    return f


def sign_board(text='ANYTHING HELPS', color='#c9a46a'):
    def f(A):
        import bpy, os
        box(f'{A.name}_sign', (0.78, 0.03, 0.44), (0, -0.5, U + 0.05), M('cardboard', color, 0.85), A.torso, 0.01)
        fnt = load_font('comic')
        for i, line in enumerate(text.split(' ', 1)):
            cu = bpy.data.curves.new(f'{A.name}_sgt{i}', 'FONT'); cu.body = line; cu.size = 0.13; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.font = fnt
            o = bpy.data.objects.new(f'{A.name}_sgt{i}', cu); bpy.context.collection.objects.link(o)
            o.data.materials.append(M('signtxt', '#2a1d17', 0.6)); o.parent = A.torso
            o.location = (0, -0.52, U + 0.12 - i * 0.15); o.rotation_euler = (math.radians(90), 0, 0)
    return f


def glow_eyes(color='#ff2a2a'):
    def f(A):
        for s in (1, -1):
            sphere(f'{A.name}_geye{s}', 0.038, (s * 0.1, -A.hr - 0.01, 0.32), mat(f'geye{color}', hexcol(color), 0.3, emit=6.0), A.head, scale=(1.3, 0.4, 0.8))
    return f


def collar(color='#ffffff'):
    def f(A):
        for s in (1, -1):
            box(f'{A.name}_collar{s}', (0.17, 0.03, 0.09), (s * 0.09, -U / 2 - 0.01, 2 * U - 0.05), M(f'{A.name}_coll', color, 0.5), A.torso, 0.01, rot=(0, s * 28, 0))
    return f


def crop_band(skin, z=0.3):
    """bare-midriff stripe for crop tops"""
    def f(A):
        box(f'{A.name}_crop', (A.tw + 0.006, U + 0.006, 0.12), (0, 0, z), M(f'{A.name}_skin', skin, 0.55), A.torso, 0.01)
    return f


def belt(color='#16161b', buckle=METAL):
    def f(A):
        box(f'{A.name}_belt', (A.tw + 0.012, U + 0.012, 0.06), (0, 0, 0.03), M(f'belt{color}', color, 0.4), A.torso, 0.01)
        box(f'{A.name}_buckle', (0.09, 0.02, 0.06), (0, -U / 2 - 0.01, 0.03), M('buckle', buckle, 0.2, metal=0.9), A.torso, 0.005)
    return f
