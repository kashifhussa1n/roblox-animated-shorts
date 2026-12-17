# QA checklist (check every stills sheet; every item here was a real bug once)

## Framing
- [ ] The subject of the line is in frame, face visible (camera on the side the character faces).
- [ ] Nothing fills the lens: walls, a character's back/hair, door frames, mailboxes, trees (move the camera or raise it).
- [ ] Interiors: camera inside the room (rooms are thin wall boxes; outside you see a floating box). Pull back + lens 18-24 instead of pushing in.
- [ ] 3D pop text (HONK!, labels) fully inside frame and not over a face.
- [ ] Aerials don't end inside a roof.

## Continuity
- [ ] No character appears twice in one frame (each actor's `vis` ranges; one actor per place per moment).
- [ ] Held props (controller, chips, gift) are only visible in their own `vis_obj` ranges - `vis(actor)` does not control them.
- [ ] Doors open/close at the right moments; nothing walks through a closed door or a wall.
- [ ] Walk direction matches `rot` (no moonwalking); feet on the floor/sidewalk (sidewalk top z=0.3).
- [ ] Seated actors use `sit=` heights (couch 0.47, chair 0.5, floor 0.3) - no floating or sinking.
- [ ] Look-alike characters get a different colour (two dark-haired kids in black read as the same person).

## Acting
- [ ] Expression changes every sentence; emotional beats are sincere (no smug/goofy faces).
- [ ] Speaking characters are lip-synced (`talk_sync`), listeners react (nod, gasp, laugh).
- [ ] Sad scenes: `EMO[0] = True`, slower cameras, warm glow/hearts only at the payoff.

## Technical
- [ ] `[film] WARNING shot gap/overlap` never printed (shots tile the timeline).
- [ ] No ghosting at cuts (handled by `film.finish()`: zero shutter + constant camera keys around cuts - keep calling it).
- [ ] Glows/emissive screens not blown out (alpha <= 0.1, emit <= 1.0).
- [ ] Captions: one word at a time, readable, not covering faces (y ~1400 of 1920). Labels at the top (y ~250).
- [ ] Music at the requested dB, voice clearly on top; listen to the first 10 s and the ending.
- [ ] Final MP4: 1080x1920, plays in a phone player, duration = voice + ~0.6 s.
