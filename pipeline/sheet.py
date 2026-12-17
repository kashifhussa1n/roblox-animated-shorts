"""Contact sheets for review. Usage:
  python pipeline/sheet.py <stills_dir>                       (uses shots.json labels)  -> sheet0.jpg, sheet1.jpg ...
  python pipeline/sheet.py <frames_dir> --every 45            (every Nth frame of a full render)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

d = sys.argv[1]
if '--every' in sys.argv:
    n = int(sys.argv[sys.argv.index('--every') + 1])
    fs = sorted(f for f in os.listdir(d) if f.endswith('.png'))[::n]
    items = [(f, f[:-4]) for f in fs]
else:
    S = json.load(open(os.path.join(d, 'shots.json')))
    items = [(f'{(a + b) // 2:05d}.png', f'{i} {lab}') for i, (a, b, lab) in enumerate(S)]
try:
    fnt = ImageFont.truetype('arialbd.ttf', 18)
except Exception:
    fnt = ImageFont.load_default()
W, H, cols, per = 270, 480, 6, 18
for p in range(0, len(items), per):
    ch = [x for x in items[p:p + per] if os.path.exists(os.path.join(d, x[0]))]
    if not ch:
        continue
    rows = (len(ch) + cols - 1) // cols
    sh = Image.new('RGB', (W * cols, H * rows)); dr = ImageDraw.Draw(sh)
    for i, (fn, lab) in enumerate(ch):
        x, y = (i % cols) * W, (i // cols) * H
        sh.paste(Image.open(os.path.join(d, fn)).convert('RGB').resize((W, H)), (x, y))
        dr.rectangle([x, y, x + W, y + 24], fill='black'); dr.text((x + 4, y + 2), lab[:30], font=fnt, fill='yellow')
    path = os.path.join(d, f'sheet{p // per}.jpg'); sh.save(path, quality=85); print('sheet', path)
