"""Generic cast: original blocky 'Roblox-style' characters built only from engine primitives (no downloaded models).
make(key, name, loc, rot, face, scale, k) -> Actor.  Add your own with register(key, **classic_kwargs) or by editing CAST.

Each entry = keyword arguments for classic.classic(): skin, shirt, pants, shoes, sole, sleeves ('short'|'long'|'full'),
hair, hair_style ('side'|'bowl'|'buzz'|'messy'|'long'|'bun'|'pigtails'|'curly'|'bald'), build ('normal'|'wide'|'slim'),
scale, atlas ('faces.png' kid face | 'faces_adult.png' adult face), layers (outfit functions, see classic.py / outfits.py)."""
from classic import (classic, hoodie, stripes, overalls, beanie, cap, headphones, glasses, mustache, earrings, cardigan,
                     sweater_vest, suit, uniform, apron, lab_coat, backpack, shades, hood_up, gold_chain, beard, zip_jacket,
                     police_cap, top_hat, flat_cap, pom_beanie, bow, kit_fringe)
from outfits import (neck_headphones, silver_chains, cat_headphones, sash, jersey, star_print, word_print, stethoscope,
                     pearls, handbag, belt, sign_board, collar)

SKIN = dict(light='#f2c39b', fair='#f6d2b0', tan='#d9a27a', brown='#a86b45', dark='#6b4128', deep='#5a3825')
BLK = '#1a1a20'
ADULT = 'faces_adult.png'

CAST = {
    # ---- kids / teens (kid face atlas)
    'HERO': dict(skin=SKIN['light'], shirt=BLK, pants='#22222a', shoes=BLK, sole='#f4f4f6', sleeves='long', hair='#4a2e1f', hair_style='messy',
                 layers=(hoodie(BLK, '#f4f4f6'), star_print('#e8e8ee', 0.5), neck_headphones(), silver_chains())),
    'LITTLE_SISTER': dict(skin=SKIN['light'], shirt='#ffb3d1', pants='#ffd9e8', shoes='#ffffff', sole='#ffb3d1', sleeves='long', scale=0.76,
                          hair='#6b3d22', hair_style='pigtails', layers=(hoodie('#ffb3d1', '#ffffff'), cat_headphones())),
    'LITTLE_BROTHER': dict(skin=SKIN['tan'], shirt='#2fae6a', pants='#2a3550', shoes='#ffffff', scale=0.8, hair='#2a1d17', hair_style='bowl',
                           layers=(cap('#e2533f'), backpack('#2f62c9'))),
    'BEST_FRIEND': dict(skin=SKIN['tan'], shirt='#2f62c9', pants='#2a2a32', shoes=BLK, sole='#f4f4f6', sleeves='long', hair='#2a1d17', hair_style='curly',
                        layers=(zip_jacket('#2f62c9', '#ffffff'), silver_chains(hip=False))),
    'BULLY': dict(skin=SKIN['dark'], shirt='#d6362f', pants='#1d1d22', shoes='#ffffff', sleeves='long', build='wide', hair='#111111', hair_style='buzz',
                  layers=(hoodie('#d6362f', '#1d1d22'), shades(), gold_chain())),
    'POPULAR_GIRL': dict(skin=SKIN['fair'], shirt='#ff8fb3', pants='#5f86d8', shoes='#ffffff', hair='#e8c35a', hair_style='long',
                         layers=(earrings(), bow('#ff6fae'))),
    'NERD': dict(skin=SKIN['light'], shirt='#ffffff', pants='#3a4256', shoes='#5a3a2a', hair='#3a2418', hair_style='side',
                 layers=(sweater_vest('#7a9a3a'), glasses())),
    'JOCK': dict(skin=SKIN['brown'], shirt='#ffffff', pants='#2a3550', shoes='#ffffff', build='wide', hair='#1b1410', hair_style='buzz',
                 layers=(jersey('23', '#ffffff'), )),
    'GAMER': dict(skin=SKIN['light'], shirt='#3b3f4c', pants='#22222a', shoes=BLK, sleeves='long', hair='#2a1d17', hair_style='messy',
                  layers=(hoodie('#3b3f4c', '#36c6ff'), headphones('#2a2a30'))),
    # ---- adults (adult face atlas)
    'MOM': dict(skin=SKIN['fair'], shirt='#7a1f2b', pants='#e8dfcc', shoes='#5a3a2a', sleeves='long', hair='#3a2418', hair_style='bun', atlas=ADULT,
                layers=(cardigan('#7a1f2b', '#7a1f2b', '#e8c35a'), pearls())),
    'DAD': dict(skin=SKIN['light'], shirt=BLK, pants='#cbbf9f', shoes='#2a1d17', build='wide', scale=1.06, hair='#1b1410', hair_style='side', atlas=ADULT,
                layers=(collar(BLK), belt(), mustache('#1b1410'))),
    'GRANDMA': dict(skin=SKIN['fair'], shirt='#c49be0', pants='#8a8f96', shoes='#5a3a2a', sleeves='long', hair='#d8d8dc', hair_style='bun', atlas=ADULT,
                    layers=(cardigan('#c49be0'), glasses(), pearls())),
    'GRANDPA': dict(skin=SKIN['light'], shirt='#5a7a4a', pants='#5a4a3a', shoes='#2a1d17', hair='#d8d8dc', hair_style='side', atlas=ADULT,
                    layers=(flat_cap('#5a4a3a'), beard('#d8d8dc'), glasses())),
    'TEACHER': dict(skin=SKIN['fair'], shirt='#8a2b3a', pants='#2a2a32', shoes='#2a1d17', sleeves='long', hair='#b0582a', hair_style='bun', atlas=ADULT,
                    layers=(cardigan('#8a2b3a'), glasses())),
    'COP': dict(skin=SKIN['brown'], shirt='#22336b', pants='#1d2340', shoes=BLK, build='wide', hair='#1b1410', hair_style='buzz', atlas=ADULT,
                layers=(uniform('#2b3f80'), police_cap(), shades())),
    'MAYOR': dict(skin=SKIN['light'], shirt=BLK, pants=BLK, shoes=BLK, sleeves='long', build='wide', hair='#8a8f96', hair_style='side', atlas=ADULT,
                  layers=(suit('#d6362f'), sash(), top_hat())),
    'SHOPKEEPER': dict(skin=SKIN['tan'], shirt='#ffffff', pants='#2a3550', shoes='#2a1d17', hair='#1b1410', hair_style='side', atlas=ADULT,
                       layers=(apron('#2f9a5a'), mustache('#1b1410'))),
    'NEIGHBOR': dict(skin=SKIN['fair'], shirt='#ff9ec4', pants='#ffffff', shoes='#ffffff', sleeves='long', hair='#2a1d17', hair_style='long', atlas=ADULT,
                     layers=(cardigan('#ff9ec4'), pearls(), handbag())),
    'CAFE_WORKER': dict(skin=SKIN['brown'], shirt='#6b4a2e', pants='#2a2a32', shoes=BLK, sleeves='long', hair='#1b1410', hair_style='buzz', atlas=ADULT,
                        layers=(hood_up('#6b4a2e'), apron('#1d1d22'))),
    'DOCTOR': dict(skin=SKIN['light'], shirt='#5aa0e8', pants='#2a3550', shoes='#ffffff', hair='#1b1410', hair_style='side', atlas=ADULT,
                   layers=(lab_coat('#5aa0e8'), stethoscope(), glasses())),
    'OLD_JOE': dict(skin=SKIN['tan'], shirt='#6b5a3a', pants='#4a4a3a', shoes='#3a2a1a', sleeves='long', hair='#8a8f96', hair_style='side', atlas=ADULT,
                    layers=(beanie('#5a5a5a'), beard('#8a8f96'), sign_board())),
    'BUS_DRIVER': dict(skin=SKIN['dark'], shirt='#2f62c9', pants='#1d2340', shoes=BLK, build='wide', scale=1.08, hair='#111111', hair_style='buzz', atlas=ADULT,
                       layers=(cap('#2f62c9'), )),
}


def register(key, **kw):
    CAST[key] = kw


def make(key, name, loc=(0, 0, 0), rot_z=0.0, face='neutral', scale=None, k=1.0):
    spec = dict(CAST[key])
    base = spec.pop('scale', 1.0)
    spec.setdefault('sleeves', 'long'); spec.setdefault('hair_style', 'bald')
    return classic(name, loc=loc, rot_z=rot_z, face=face, scale=(scale if scale is not None else base * k), **spec)
