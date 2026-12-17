# Film recipes (copy into film.py and adapt)

All snippets assume `from film import *`, `import town2, sets as KS`, and sets built at `NB=0`, `BED=1200` etc.

## Establishing aerial -> street (hook beat)
```python
f0, f1 = F(0, 0), F(0, 1); fm = F(0, 0.55)
shot(f0, fm, (-34, -40, 34), (-14, -5, 12), (0, 10, 2), (0, 11, 1.5), 20, 22, 0.15, 'aerial', whip=False)
shot(fm + 1, f1, (-3.5, -1.2, 1.5), (-1.5, -1.0, 1.6), (6, 6.6, 1.4), (7, 6.6, 1.6), 28, 28, 0.2, 'street')
ftext('rule', '24 HOURS', (5.0, 5.6, 3.1), WF(0, 'twenty'), 46, '#ffd000', 0.62)
car = town2.inst('drive', town2.car_proto(2), (10, -2.4, 0.05), 0); keyloc(car, f0, (10, -2.4, 0.05)); keyloc(car, f1 + 20, (40, -2.4, 0.05))
```

## A townsperson gets the consequence (gag beat)
```python
f0, f1 = F(1, 0), F(1, 1); fh = WF(1, 'honk')
act(patel, f0, f1, [(f0, 'push', 'angry'), (fh, 'shock', 'terror'), (fh + 1, 'jump')], (63.6, -2.5, 0), 90, sit=0.78)
ftext('honk', 'HONK!', (66.2, -2.5, 2.4), fh, 30, '#ff3b3b', 0.55)
shot(f0, f1, (68.6, -10.8, 2.3), (68.4, -10.0, 2.2), (67.2, -2.8, 1.2), (67.2, -2.8, 1.25), 22, 23, 0.25, 'honk')
vis(patel, (f0, f1))
```

## Something flies and hits (pie / drink / water)
```python
pie = KS.pie('pie1')
for f in range(f0, f1 + 1):
    u = max(0, min(1, (f - fp) / 6)); p = Vector(A).lerp(Vector(B), u); p.z += 0.5 * 4 * u * (1 - u)
    keyloc(pie, f, p)
vis_obj(pie, (f0, fp + 6))
spl = KS.splat('splat1', (0, -victim.hr - 0.03, victim.hh * 0.45), victim.head, 1.25); vis_obj(spl, (fp + 6, f1))
KS.drop_blob('blob', (x, y, 3.6), (x, y, 2.35), f_hit - 7, f_hit, 0.5)      # water from nowhere + splash
```

## Couch scene (two kids, TV in front)
```python
SEAT = 0.47; A_SEAT = (BED + 1.45, 0.55, 0); B_SEAT = (BED + 2.6, 0.55, 0)
act(sis, f0, f1, [(f0, dict(arm_l=(-70, 0, 15), arm_r=(-70, 0, -15), head=(0, 0, -25)), 'joy')], A_SEAT, 180, sit=SEAT)
act(hero, f0, f1, [(f0, dict(arm_l=(-70, 0, 15), arm_r=(-70, 0, -15)), 'grin')], B_SEAT, 180, sit=SEAT)
pad = KS.controller_prop('pad'); hold_prop(pad, hero, 'arm_r', (0.1, -0.2, -0.75), (90, 0, 0)); vis_obj(pad, (f0, f1))
shot(f0, f1, (BED + 2.0, 3.5, 1.5), (BED + 2.0, 3.3, 1.48), (BED + 2.0, 0.55, 1.1), (BED + 2.0, 0.55, 1.1), 22, 23, 0.05, 'couch')
```

## Knock -> door opens -> character in the doorway
```python
door = H['door']; keyrot(door, 1, 0)
for k in range(3):
    f = fk + k * 5; keyrot(door, f, 0); keyrot(door, f + 1, 1.5); keyrot(door, f + 2, -0.5); keyrot(door, f + 4, 0); knock_event(f)
keyrot(door, f_open - 1, 0); keyrot(door, f_open + 8, 82)          # opens into the bedroom
```

## Emotional reveal (note in close-up, lines appear as they are read)
```python
EMO[0] = True
note = KS.sticky_note('note', (BED + 1.0, -3.0, 1.2), (90, 0, 0), lines=(), s=1.0); note.scale = (1.55, 1.8, 1.0)
for i, ln in enumerate(LINES):
    o = KS.text(f'nl{i}', ln, (BED + 1.0, -3.012, 1.62 - i * 0.115), 0.07, '#2f62c9', font=KS.COMIC)
    keyscale(o, 1, 0); fa = WF(b, ln.split()[0]) - 2; keyscale(o, fa, 0); keyscale(o, fa + 3, 1)
shot(F(b, 0), F(b, 0.35), (BED + 1.0, -4.15, 1.2), (BED + 1.0, -4.0, 1.2), (BED + 1.0, -3.0, 1.2), (BED + 1.0, -3.0, 1.2), 28, 30, 0.03, 'note')
```

## Warm feeling / love payoff
```python
g = KS.warm_glow('glow', hero); keyscale(g, 1, 0); keyscale(g, fw - 1, 0); keyscale(g, fw + 8, 1.2)
KS.hearts('h', (x, y, 2.0), fw, 8, seed=1, color='#ff8fb3', size=0.15)
sparkle_burst('spk', (x, y, 2.2), fw, 14, 1.3, '#ffd38a')
```

## Ending pull-back (through the bedroom window)
```python
shot(F(last, 0.6) + 1, END(), (BED - 1.2, 2.2, 1.6), (BED - 2.3, 4.0, 2.2), (BED + 2.0, 0.55, 1.2), (BED + 2.0, 0.55, 1.2), 22, 22, 0.03, 'pull back')
```
