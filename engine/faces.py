"""Generate the face atlas (4x4 cells, transparent background) used by every character.
Run:  blender -b --factory-startup -P faces.py -- <out.png>
Cells (index = row*4 + col, row 0 = top):
 0 neutral      1 neutral_talk  2 happy        3 happy_talk
 4 shocked      5 sad           6 sad_talk     7 angry
 8 angry_talk   9 smug         10 scared      11 scared_talk
12 blink       13 determined   14 det_talk    15 bored
"""
import sys, numpy as np

ADULT = '--adult' in sys.argv
CELL = 512
SS = 2                      # supersample factor
N = CELL * SS
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N   # 0..1, y down


def cov(d, w=1.5 / N):
    """coverage from signed distance (negative inside)"""
    return np.clip(0.5 - d / w, 0, 1)


def ellipse(cx, cy, rx, ry, rot=0.0):
    x, y = xx - cx, yy - cy
    c, s = np.cos(rot), np.sin(rot)
    xr, yr = x * c + y * s, -x * s + y * c
    k = np.sqrt((xr / rx) ** 2 + (yr / ry) ** 2)
    return (k - 1) * min(rx, ry)


def capsule(ax, ay, bx, by, r):
    px, py = xx - ax, yy - ay
    dx, dy = bx - ax, by - ay
    h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - dx * h, py - dy * h) - r


def arc(cx, cy, rx, ry, a0, a1, r, n=40):
    """thick arc made of capsules; angles in radians, y down"""
    d = np.full((N, N), 9.0, np.float32)
    ts = np.linspace(a0, a1, n)
    pts = [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in ts]
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, capsule(ax, ay, bx, by, r))
    return d


INK = (0.06, 0.05, 0.07)
WHITE = (1, 1, 1)
MOUTH = (0.35, 0.07, 0.10)
TONGUE = (0.93, 0.42, 0.45)
TEETH = (0.98, 0.97, 0.95)


class Cell:
    def __init__(self):
        self.rgb = np.zeros((N, N, 3), np.float32)
        self.a = np.zeros((N, N), np.float32)

    def paint(self, d, col):
        c = cov(d)
        self.rgb = self.rgb * (1 - c[..., None]) + np.array(col, np.float32) * c[..., None]
        self.a = self.a + c * (1 - self.a)

    def clip_paint(self, d, clipd, col):
        c = cov(d) * cov(clipd)
        self.rgb = self.rgb * (1 - c[..., None]) + np.array(col, np.float32) * c[..., None]
        self.a = self.a + c * (1 - self.a)


EYE_Y, EYE_DX = 0.46, 0.13


def eyes(cl, kind='open', look=(0, 0), lid=0.0):
    for side in (-1, 1):
        ex = 0.5 + side * EYE_DX
        if kind == 'closed_happy':
            cl.paint(arc(ex, EYE_Y + 0.02, 0.045, 0.04, np.pi * 1.1, np.pi * 1.9, 0.011), INK)
            continue
        if kind == 'closed':
            cl.paint(capsule(ex - 0.045, EYE_Y + 0.01, ex + 0.045, EYE_Y + 0.01, 0.01), INK)
            continue
        if kind == 'wide':
            cl.paint(ellipse(ex, EYE_Y, 0.06, 0.075), INK)
            cl.paint(ellipse(ex, EYE_Y, 0.048, 0.063), WHITE)
            cl.paint(ellipse(ex + look[0] * 0.015, EYE_Y + look[1] * 0.015, 0.02, 0.024), INK)
            continue
        # standard expressive eye: white with black outline + small pupil (the approved 'vibe' eye)
        ox, oy = ex, EYE_Y
        ry = 0.056 if ADULT else 0.064
        outer = ellipse(ox, oy, 0.052, ry)
        white = ellipse(ox, oy, 0.04, ry - 0.012)
        pupil = ellipse(ox + look[0] * 0.016, oy + look[1] * 0.018, 0.018, 0.022)
        if lid > 0:
            cut = (oy - 0.064) + lid * 0.128
            keep = cut - yy           # >0 above the lid: removed
            outer = np.maximum(outer, keep); white = np.maximum(white, keep); pupil = np.maximum(pupil, keep)
        cl.paint(outer, INK); cl.paint(white, WHITE); cl.paint(pupil, INK)
        if ADULT:   # soft crease under the eye = a few years older, not elderly
            cl.paint(arc(ox, oy + 0.05, 0.04, 0.018, np.pi * 0.2, np.pi * 0.8, 0.0045), INK)
        if lid > 0:
            cl.paint(capsule(ox - 0.056, cut, ox + 0.056, cut, 0.01), INK)


def brows(cl, tilt=0.0, raise_=0.0, thick=0.011):
    thick = thick * (1.35 if ADULT else 1.0)
    """tilt>0 = angry (inner ends down), tilt<0 = sad/worried"""
    for side in (-1, 1):
        ex = 0.5 + side * EYE_DX
        y = EYE_Y - 0.11 - raise_
        inner, outer = ex - side * 0.045, ex + side * 0.045
        cl.paint(capsule(inner, y + tilt * 0.04, outer, y - tilt * 0.02, thick), INK)


def mouth_smile(cl, w=0.09, depth=0.04, y=0.66):
    w *= 0.7; depth *= 0.7
    cl.paint(arc(0.5, y - depth, w, depth * 1.6, np.pi * 0.15, np.pi * 0.85, 0.011), INK)


def mouth_frown(cl, w=0.08, y=0.68):
    w *= 0.65
    cl.paint(arc(0.5, y + 0.03, w, 0.035, np.pi * 1.15, np.pi * 1.85, 0.011), INK)


def mouth_line(cl, w=0.07, y=0.65, tilt=0.0):
    w *= 0.6
    cl.paint(capsule(0.5 - w, y + tilt, 0.5 + w, y - tilt, 0.01), INK)


def mouth_open(cl, cx=0.5, cy=0.65, rx=0.085, ry=0.06, teeth=True, flat_top=True):
    rx *= 0.68; ry *= 0.68
    m = ellipse(cx, cy, rx, ry)
    if flat_top:
        m = np.maximum(m, (cy - ry * 0.45) - yy)  # D shape: flat top
    cl.paint(m + 0.008, INK)
    cl.paint(m, MOUTH)
    cl.clip_paint(ellipse(cx, cy + ry * 0.75, rx * 0.65, ry * 0.5), m, TONGUE)
    if teeth:
        cl.clip_paint(np.abs(yy - (cy - ry * 0.4)) - ry * 0.18, m, TEETH)


def build():
    cells = []
    # 0 neutral
    c = Cell(); eyes(c); brows(c); mouth_smile(c, 0.07, 0.025); cells.append(c)
    # 1 neutral talk
    c = Cell(); eyes(c); brows(c); mouth_open(c, ry=0.05, rx=0.07); cells.append(c)
    # 2 happy
    c = Cell(); eyes(c, 'closed_happy'); brows(c, raise_=0.02); mouth_smile(c, 0.11, 0.05); cells.append(c)
    # 3 happy talk
    c = Cell(); eyes(c, 'closed_happy'); brows(c, raise_=0.02); mouth_open(c, rx=0.11, ry=0.08); cells.append(c)
    # 4 shocked
    c = Cell(); eyes(c, 'wide'); brows(c, -0.3, 0.05); mouth_open(c, ry=0.085, rx=0.06, teeth=False, flat_top=False); cells.append(c)
    # 5 sad
    c = Cell(); eyes(c, look=(0, 0.5)); brows(c, -0.7); mouth_frown(c); cells.append(c)
    # 6 sad talk
    c = Cell(); eyes(c, look=(0, 0.5)); brows(c, -0.7); mouth_open(c, ry=0.045, rx=0.06, teeth=False); cells.append(c)
    # 7 angry
    c = Cell(); eyes(c, lid=0.25); brows(c, 0.9, -0.01, 0.024); mouth_frown(c, 0.07); cells.append(c)
    # 8 angry talk (shout)
    c = Cell(); eyes(c, lid=0.25); brows(c, 0.9, -0.01, 0.024); mouth_open(c, rx=0.1, ry=0.08); cells.append(c)
    # 9 smug
    c = Cell(); eyes(c, lid=0.45, look=(0.6, 0)); brows(c, 0.2, 0.01)
    c.paint(arc(0.52, 0.62, 0.055, 0.035, np.pi * 0.1, np.pi * 0.75, 0.011), INK); cells.append(c)
    # 10 scared
    c = Cell(); eyes(c, 'wide', look=(0, 0.3)); brows(c, -0.8, 0.06)
    for i in range(5):
        x0 = 0.445 + i * 0.022
        c.paint(capsule(x0, 0.66 + (0.008 if i % 2 else -0.008), x0 + 0.022, 0.66 + (-0.008 if i % 2 else 0.008), 0.008), INK)
    cells.append(c)
    # 11 scared talk
    c = Cell(); eyes(c, 'wide', look=(0, 0.3)); brows(c, -0.8, 0.06); mouth_open(c, rx=0.075, ry=0.07); cells.append(c)
    # 12 blink
    c = Cell(); eyes(c, 'closed'); brows(c); mouth_smile(c, 0.07, 0.025); cells.append(c)
    # 13 determined
    c = Cell(); eyes(c, lid=0.15); brows(c, 0.5, 0.0, 0.024); mouth_line(c, 0.07, tilt=0.008); cells.append(c)
    # 14 determined talk
    c = Cell(); eyes(c, lid=0.15); brows(c, 0.5, 0.0, 0.024); mouth_open(c, rx=0.08, ry=0.055); cells.append(c)
    # 15 bored
    c = Cell(); eyes(c, lid=0.48, look=(0.8, 0.2)); brows(c, 0.06, -0.01)   # 15 nonchalant
    c.paint(arc(0.535, 0.62, 0.042, 0.02, np.pi * 0.15, np.pi * 0.7, 0.01), INK); cells.append(c)

    if ADULT:   # serious default + warm (not goofy) smile for parents
        c = Cell(); eyes(c, lid=0.2); brows(c, 0.1); mouth_line(c, 0.06); cells[0] = c
        c = Cell(); eyes(c, lid=0.15); brows(c, 0.06); mouth_open(c, ry=0.04, rx=0.06); cells[1] = c
        c = Cell(); eyes(c, look=(0, 0.1)); brows(c, -0.15, 0.01); mouth_smile(c, 0.075, 0.025); cells[2] = c
        c = Cell(); eyes(c); brows(c, -0.1, 0.01); mouth_open(c, rx=0.08, ry=0.05); cells[3] = c
    atlas = np.zeros((CELL * 4, CELL * 4, 4), np.float32)
    for i, c in enumerate(cells):
        r, col = divmod(i, 4)
        rgba = np.dstack([c.rgb, c.a]).reshape(CELL, SS, CELL, SS, 4).mean(axis=(1, 3))
        atlas[r * CELL:(r + 1) * CELL, col * CELL:(col + 1) * CELL] = rgba
    return atlas


if __name__ == '__main__':
    import bpy
    out = sys.argv[sys.argv.index('--') + 1]
    atlas = build()
    H, W = atlas.shape[:2]
    img = bpy.data.images.new('faces', W, H, alpha=True)
    img.pixels.foreach_set(np.flipud(atlas).ravel())   # blender pixels start bottom-left
    img.filepath_raw = out
    img.file_format = 'PNG'
    img.save()
    print('wrote', out)
