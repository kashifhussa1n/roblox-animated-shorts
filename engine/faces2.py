"""Layered face sheets: one 4x4 atlas of EYES (+brows) and one of MOUTHS, combined in the shader.
Run: blender -b -P faces2.py -- <out_prefix> [--adult]   ->  <prefix>_eyes.png, <prefix>_mouth.png"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import faces as Fz
from faces import (Cell, eyes, brows, ellipse, capsule, arc, mouth_smile, mouth_frown, mouth_line, mouth_open,
                   INK, WHITE, MOUTH, TONGUE, TEETH, EYE_Y, EYE_DX, CELL, SS, xx, yy, cov)

EYES = ['normal', 'wide', 'half', 'closed', 'happy', 'squint', 'side_l', 'side_r',
        'terror', 'worried', 'angry', 'scared', 'wink', 'up', 'down', 'cry']
MOUTHS = ['flat', 'smile', 'open_smile', 'laugh', 'frown', 'o', 'talk', 'talk_wide',
          'grimace', 'grimace_wide', 'scream', 'smirk', 'wavy', 'yawn', 'grin', 'ah']
MY = 0.65


def tiny_pupil_wide(c):
    for s in (-1, 1):
        ex = 0.5 + s * EYE_DX
        c.paint(ellipse(ex, EYE_Y, 0.064, 0.08), INK); c.paint(ellipse(ex, EYE_Y, 0.052, 0.068), WHITE)
        c.paint(ellipse(ex, EYE_Y, 0.011, 0.013), INK)


def eye_cells():
    out = []
    for name in EYES:
        c = Cell()
        if name == 'normal': eyes(c); brows(c)
        elif name == 'wide': eyes(c, 'wide'); brows(c, -0.3, 0.05)
        elif name == 'half': eyes(c, lid=0.45); brows(c, 0.15)
        elif name == 'closed': eyes(c, 'closed'); brows(c)
        elif name == 'happy': eyes(c, 'closed_happy'); brows(c, raise_=0.02)
        elif name == 'squint': eyes(c, lid=0.62); brows(c, 0.45)
        elif name == 'side_l': eyes(c, look=(-1.0, 0.1)); brows(c, 0.1)
        elif name == 'side_r': eyes(c, look=(1.0, 0.1)); brows(c, 0.1)
        elif name == 'terror': tiny_pupil_wide(c); brows(c, -0.9, 0.07)
        elif name == 'worried': eyes(c, look=(0, 0.3)); brows(c, -0.7)
        elif name == 'angry': eyes(c, lid=0.25); brows(c, 0.95, -0.01, 0.024)
        elif name == 'scared': eyes(c, 'wide', look=(0, 0.3)); brows(c, -0.8, 0.06)
        elif name == 'wink':
            ex = 0.5 - EYE_DX; c2 = Cell(); eyes(c2); c.rgb, c.a = c2.rgb.copy(), c2.a.copy()
            # erase right eye area then draw a closed arc there
            m = cov(ellipse(0.5 + EYE_DX, EYE_Y, 0.07, 0.08)); c.a *= (1 - m)
            c.paint(arc(0.5 + EYE_DX, EYE_Y + 0.02, 0.045, 0.04, np.pi * 1.1, np.pi * 1.9, 0.011), INK)
            brows(c, 0.1)
        elif name == 'up': eyes(c, look=(0, -1.0)); brows(c, -0.25, 0.04)
        elif name == 'down': eyes(c, look=(0, 1.0), lid=0.2); brows(c, -0.3)
        elif name == 'cry':
            eyes(c, look=(0, 0.3)); brows(c, -0.8)
            for s in (-1, 1):
                c.paint(capsule(0.5 + s * EYE_DX, EYE_Y + 0.06, 0.5 + s * EYE_DX, EYE_Y + 0.2, 0.012), (0.45, 0.7, 1.0))
        out.append(c)
    return out


def grimace(c, w=0.085, h=0.04):
    box = np.maximum(np.abs(xx - 0.5) - w, np.abs(yy - MY) - h) - 0.01
    c.paint(box + 0.008, INK); c.paint(box, TEETH)
    c.paint(capsule(0.5 - w, MY, 0.5 + w, MY, 0.004), INK)
    for k in range(-2, 3):
        c.paint(capsule(0.5 + k * w / 2.5, MY - h, 0.5 + k * w / 2.5, MY + h, 0.003), INK)


def mouth_cells():
    out = []
    for name in MOUTHS:
        c = Cell()
        if name == 'flat': mouth_line(c, 0.085)
        elif name == 'smile': mouth_smile(c, 0.11, 0.04)
        elif name == 'open_smile': mouth_open(c, rx=0.131, ry=0.087)
        elif name == 'laugh': mouth_open(c, rx=0.167, ry=0.138)
        elif name == 'frown': mouth_frown(c, 0.11)
        elif name == 'o': mouth_open(c, rx=0.065, ry=0.087, teeth=False, flat_top=False)
        elif name == 'talk': mouth_open(c, rx=0.102, ry=0.065)
        elif name == 'talk_wide': mouth_open(c, rx=0.138, ry=0.109)
        elif name == 'grimace': grimace(c, 0.1, 0.048)
        elif name == 'grimace_wide': grimace(c, 0.13, 0.065)
        elif name == 'scream': mouth_open(c, rx=0.123, ry=0.189, teeth=False, flat_top=False)
        elif name == 'smirk': c.paint(arc(0.53, MY - 0.035, 0.05, 0.032, np.pi * 0.1, np.pi * 0.75, 0.011), INK)
        elif name == 'wavy':
            for i in range(5):
                x0 = 0.445 + i * 0.022
                c.paint(capsule(x0, MY + (0.008 if i % 2 else -0.008), x0 + 0.022, MY + (-0.008 if i % 2 else 0.008), 0.008), INK)
        elif name == 'yawn': mouth_open(c, rx=0.087, ry=0.160, teeth=False, flat_top=False)
        elif name == 'grin': mouth_open(c, rx=0.174, ry=0.080)
        elif name == 'ah': mouth_open(c, cy=MY + 0.01, rx=0.102, ry=0.102, teeth=False)
        out.append(c)
    return out


def sheet(cells):
    atlas = np.zeros((CELL * 4, CELL * 4, 4), np.float32)
    for i, c in enumerate(cells):
        r, col = divmod(i, 4)
        rgba = np.dstack([c.rgb, c.a]).reshape(CELL, SS, CELL, SS, 4).mean(axis=(1, 3))
        atlas[r * CELL:(r + 1) * CELL, col * CELL:(col + 1) * CELL] = rgba
    return atlas


if __name__ == '__main__':
    import bpy
    pre = sys.argv[sys.argv.index('--') + 1]
    for tag, cells in (('eyes', eye_cells()), ('mouth', mouth_cells())):
        a = sheet(cells); H, W = a.shape[:2]
        img = bpy.data.images.new(tag, W, H, alpha=True)
        img.pixels.foreach_set(np.flipud(a).ravel()); img.filepath_raw = f'{pre}_{tag}.png'; img.file_format = 'PNG'; img.save()
        print('wrote', f'{pre}_{tag}.png')
