# Engine API (engine/*.py, runs inside Blender)

## Conventions
- Metres, Z up, 30 fps, portrait 1080x1920. A scale-1 kid is ~2.2 m tall (blocky proportions); indoors use `k=0.85`.
- Characters face **-Y** at `rot=0`. `rot=90` faces +X, `180` faces +Y, `-90` faces -X. Facing for angle t: `(sin t, -cos t)`.
- A camera sees a face only from in front of it: put the camera on the side the character faces (dot product > 0.5).
- Sets live side by side on X, 100+ m apart (`NB=0, WED=400, CAFE=520, FOUNT=640, MEET=800, SHOW=900, CLASS=1000, DINE=1100, BED=1200`).

## film.py (import with `from film import *`)
| call | what it does |
|---|---|
| `film.setup()` | parse CLI, load `voice/timing.json` + `words.json`, reset scene, sky, sun, camera |
| `F(b, frac)` | frame at fraction of beat b |
| `WF(b, 'word', k=0, end=False)` | frame where that word is spoken |
| `END()` | last frame |
| `shot(f0, f1, cam_from0, cam_from1, look_at0, look_at1, lens0, lens1, shake, label)` | camera move; tile the timeline |
| `EMO[0] = True` | emotional half: no whip pans, half shake |
| `mk(cast_key, name, loc, rot, face=, k=)` | create an actor (cast.py key or a callable) |
| `act(A, f0, f1, beats, loc, rot, sit=None, ph=, energy=)` | hold position, play beats `[(frame, pose, expr), ...]`; `sit`=seat height |
| `walk_to(A, f0, f1, a, b, rot, beats, speed, run_=False)` | straight walk/run; rot must match travel direction |
| `talk_sync(A, beat, i0, i1, rest=, shapes=)` | lip-sync to beat words (crying: `shapes=('o','wavy')`) |
| `vis(A, (f0,f1), ...)` | actor visible only in ranges (adjacent ranges are fine) |
| `vis_obj(obj, ...)` | same for props |
| `hold_prop(obj, A, 'arm_r'|'arm_l'|'torso', loc, rot)` | parent prop to a hand; give it its own `vis_obj` |
| `ftext(name, 'HONK!', loc, frame, dur, color, size)` | 3D pop word facing camera + crash zoom |
| `blush(A, f_on, f_off)` | red cheeks |
| `keyloc / keyrot / keyscale(obj, frame, value)` | raw keys (doors: `keyrot(hinge, f, deg)`) |
| `knock_event(frame)` | tells the mixer to add a knock SFX |
| `film.finish()` / `film.render()` | cut handling, motion blur, root holds, warm look / render by mode |

**Poses** (acting2.POSES): rest shock hands_head point point_l recoil slump cheer shrug facepalm lean_in cross_arms wave think present sad look_up look_down sing laugh reach_up push hug_self proud. A dict works too: `dict(arm_r=(-95,0,-18), head=(10,0,0), torso=(8,0,0))` (degrees; arm X -90 = forward, -170 = up).
**Overlays**: nod shake jump tremble bounce stomp.
**Expressions** (rig.EXPR): neutral serious talk happy happy_talk joy grin shocked gasp shock terror scream sad sad_talk worried angry angry_talk furious smug bored scared scared_talk blink determined det_talk sus side_l side_r wink cry relief confused lookup lookdown panic sleepy laugh proud.

## Sets (sets.py)
`wedding(ox)`, `cafe(ox)` -> `H['cup']`, `meeting(ox)`, `fountain_plaza(ox)`, `shower(ox)`, `classroom(ox)`, `dining(ox)`, `bedroom_hall(ox)` -> `door, ldoor, screen, tv_p1, tv_p2, tv_win, cal, cal_a, cal_a_x, cal_b, cal_b_h, alarms, piggy, bedlamp, trash`.
Neighborhood: `town2.neighborhood(0, hero_x=0)` - road along X at y=0, sidewalks y 5..8.2 (top z 0.3), hero house porch at (0, 15.4, 0.3), crosswalk x=70. `town2.car(...)`, `town2.inst(name, proto, loc, rot, s)` for more houses/trees/cars.
Props: `pie, splat, plate, goggles(name, A), controller_prop, cord, gift_box, sticky_note(lines=...), warm_glow(name, A), hearts, splash, drop_blob, pop_in, bulb_horn, chair, window, room, wall_x/wall_y (door gaps), text`.

## Cast (cast.py)
Keys: HERO LITTLE_SISTER LITTLE_BROTHER BEST_FRIEND BULLY POPULAR_GIRL NERD JOCK GAMER MOM DAD GRANDMA GRANDPA TEACHER COP MAYOR SHOPKEEPER NEIGHBOR CAFE_WORKER DOCTOR OLD_JOE BUS_DRIVER.
Add: `cast.register('ROBOT', skin='#c9ccd2', shirt='#2f62c9', hair_style='bald', layers=(glasses(),))`. Outfit layers live in classic.py / outfits.py.

## Mascot (mascot.py)
`hidden_cat(name, loc, rot_z, f0, f1, mode='bob'|'peek'|'walk', scale=height_m)`. Set `RSS_MASCOT_GLB=/path/model.glb` to use your own model as-is; otherwise a procedural kitten.

## Environment variables
`RSS_BLENDER` (blender exe), `RSS_TITLE_FONT` (bold .ttf for 3D text + captions), `RSS_FONT_DIRS`, `RSS_TEX`, `RSS_MASCOT_GLB`, `RSS_HAIR_KIT` (optional hair-parts .glb).
