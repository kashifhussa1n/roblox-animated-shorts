---
name: roblox-story-shorts
description: Make Roblox-style 3D animated story Shorts/Reels/TikToks ("In this town, every time you lie, you shrink...") fully in Blender from a script - blocky characters with changing faces and lip-sync, a detailed toy town, interiors, camera shots, SFX, music bed, one-word captions, 1080x1920 MP4. Use when the user wants a Roblox-style animated short, an "In this town/world..." story video, a Blender cartoon short from a script, or to edit/re-render one made with this skill.
---

# Roblox Story Shorts (Blender)

You turn a short story script into a finished vertical video: **script -> beats -> voice -> timing -> film.py (Blender) -> stills QA -> full render -> mix + captions -> MP4**.
Everything runs from the command line. Work only with the scripts in this folder; never hand-edit generated files you can regenerate.

`<skill>` below = this folder. `<project>` = the user's project folder (keep it outside `<skill>`).
Use the user's Python (3.10+) for `pipeline/*.py`; Blender is found automatically or via the `RSS_BLENDER` env var.

## 0. One-time setup (check first, every session)
```
python <skill>/pipeline/doctor.py [<project>]
python <skill>/pipeline/setup_assets.py            # face atlases (required). add --textures for CC0 ground textures (optional)
pip install numpy soundfile scipy faster-whisper pillow
```
Fix every FAIL before continuing. WARN lines are optional.

## 1. Script (show it to the user BEFORE making anything)
- Read `references/story-formula.md` and write/improve the script with that formula: rule in the first sentence, 2-3 fast town examples, "And then there's me/my ___", misdirection, reveal, callback ending.
- Format: one beat (sentence or two) per line; character lines as `NAME: text`. Aim for 150-450 words (50-110 s at kid-narrator speed).
- **Stop and get the user's approval / edits on the script.** Do not render anything before that.

## 2. Create the project
```
python <skill>/pipeline/new_project.py <project> script.txt --title "My Short"
```
Then edit `<project>/project.json`:
- `speakers.<id>.cast`: a key from `engine/cast.py` (HERO, LITTLE_SISTER, BEST_FRIEND, BULLY, MOM, DAD, TEACHER, ...).
- `speakers.<id>.pitch/tempo`: kid narrator from an adult TTS voice = pitch 1.4, tempo 0.9; little kid = 1.3 / 0.88.
- `music` (file + `db`, default -25), `labels` (top day/time cards), `sfx` cues (see `pipeline/mix.py` docstring).

## 3. Voice
Generate TTS with whatever the user has (ElevenLabs, OpenAI, Kokoro, Piper, a mic). See `references/voice-guide.md`.
- Narrator: ONE file with all narrator beats in order -> `project.json voice.narration`.
- Each character line: its own file -> `voice.clips` keyed `"<who>:<exact text>"` or beat index.
```
python <skill>/pipeline/voice.py <project>          # -> voice/voice_final.wav, words.json, timing.json
```
No audio yet? `python <skill>/pipeline/estimate_timing.py <project>` lets you block the film first (re-run voice.py later; shots follow the new timing automatically because everything is keyed to beats).

## 4. Film
`<project>/film.py` starts as `templates/film_template.py`: it auto-blocks any script so a draft renders immediately. Replace the auto-blocking with story-specific scenes:
- Read `references/engine-api.md` (coordinates, helpers) and `references/film-recipes.md` (copy-paste scene recipes) first.
- One `shot()` per visual idea; shots must tile the whole timeline with no gaps. Use `F(beat, fraction)` and `WF(beat, 'word')` for timing - never hard-coded frame numbers.
- **Change the face expression every sentence.** Emotional scenes: sincere faces (sad/cry/worried/relief), no goofy faces, `EMO[0] = True` (no whip pans).
- Give the town life: walkers, cars, props, the hidden mascot (easter egg) in 2+ places.

## 5. Stills QA (mandatory before the full render)
```
python <skill>/pipeline/render.py <project> stills        # one frame per shot + renders/stills/sheet*.jpg
```
Open every `sheet*.jpg` and check each shot against `references/qa-checklist.md` (subject visible and facing camera, nothing blocking the lens, no character in two places, props hidden when not held, text inside frame...). Fix film.py and re-run until every shot passes. Use `render.py <project> probe 120,480` to list visible actors at frames.

## 6. Full render
```
python <skill>/pipeline/render.py <project> anim --workers 2
```
Live progress bar; resumable (re-run the same command after a crash; delete 0-byte PNGs first). ~3-6 s per frame on a mid GPU.
Then look at `python <skill>/pipeline/sheet.py <project>/renders/frames --every 45` and re-render bad ranges by deleting those PNGs and re-running.

## 7. Mix, captions, encode
```
python <skill>/pipeline/mix.py <project>            # out/mix.wav + out/captions.ass (add --nomusic for a version without music)
python <skill>/pipeline/encode.py <project> --name final
```
Deliver `out/final.mp4` (1080x1920, H.264/AAC). Offer a no-music version if the user may add trending audio in-app.

## Rules
- Script approval before any rendering. Never invent facts about the user's channel; ask.
- Keep the user's characters/assets exactly as given (use `RSS_MASCOT_GLB`, extra cast entries) - never restyle a model they supplied.
- Music level: keep the user's requested dB; the mixer never ducks or limits the music, it only scales voice+SFX to fit.
- Don't download random assets. The engine is fully procedural; only optional CC0 textures are fetched by setup.
- Long steps (stills of a big town, full renders) take minutes to hours: run them in the background and report progress.
- Report honestly: what was verified (stills checked, frames sampled) and what was not.


## Writing the script
Before writing or rewriting any story script, read `references/script-playbook.md` and follow it.
