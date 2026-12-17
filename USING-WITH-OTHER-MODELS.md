# Using this skill with any model / agent

The skill is just files + shell commands, so any agent that can **read files and run a terminal** can use it
(GLM, Kimi, Qwen, DeepSeek, GPT, Gemini, Claude...). Pick your tool below. In every case:

1. Install the requirements once (Blender 4.2+, ffmpeg, Python 3.10+, `pip install numpy soundfile scipy faster-whisper pillow`).
2. Run `python pipeline/setup_assets.py` and `python pipeline/doctor.py` once.
3. Give the agent the starter prompt at the bottom of this page.

## Claude Code
Copy the folder to `~/.claude/skills/roblox-story-shorts` (all projects) or `<project>/.claude/skills/roblox-story-shorts`.
It is picked up automatically from the `description` in `SKILL.md`; or type "use the roblox-story-shorts skill".

## OpenAI Codex CLI / any tool that reads AGENTS.md (OpenCode, Crush, Amp, Jules...)
Open the agent **inside this folder** (it reads `AGENTS.md`, which points to `SKILL.md`), or from your project folder add one line
to your own `AGENTS.md`: `For Roblox-style shorts follow path/to/roblox-story-shorts/SKILL.md`.

## GLM (Zhipu / Z.ai) models
- **Via Claude Code**: Z.ai offers an Anthropic-compatible endpoint. Set in your shell before `claude`:
  `ANTHROPIC_BASE_URL=https://api.z.ai/api/anthropic` and `ANTHROPIC_AUTH_TOKEN=<your z.ai key>` (model e.g. `glm-5.x`; check Z.ai docs
  for the current model name). The skill then works exactly as in Claude Code.
- **Via OpenCode / Crush / Kilo / Cline / Roo**: choose the Z.ai (GLM) provider in the tool's model settings, open the agent in this
  folder (or point it at `SKILL.md`).

## Gemini CLI
Add to `GEMINI.md` in your project: `Follow the workflow in /path/to/roblox-story-shorts/SKILL.md for Roblox-style shorts.`
(or open Gemini CLI inside this folder and tell it to read SKILL.md).

## Cursor / Windsurf / VS Code agents
Add a rule file (`.cursor/rules/roblox-shorts.mdc` or the tool's equivalent) containing: `When asked for a Roblox-style animated
short, read and follow /path/to/roblox-story-shorts/SKILL.md step by step.` Use Agent mode (it needs the terminal).

## Aider / plain chat models (no tool use)
Run the commands yourself: the model writes `script.txt` and `film.py`, you run `pipeline/*.py` and paste back errors and the
stills sheet. `SKILL.md` is written so a human can follow it too.

## Tips for weaker / smaller models
- Keep `film.py` edits small and re-run `render.py <project> stills` after each scene; paste the `sheet*.jpg` back if the model
  can see images (vision models catch framing problems much faster).
- Point them at `references/film-recipes.md`: copying a recipe and changing coordinates works better than writing scenes from scratch.
- If a model invents functions, tell it: "only use functions listed in references/engine-api.md".
- The auto-blocking template already renders a complete draft, so even a model that fails to customise scenes still gives a video.

## Starter prompt (copy-paste)
```
Use the roblox-story-shorts toolkit at <path>. Read SKILL.md first and follow it exactly.
Story idea: <your idea, or paste your script>.
Write/improve the script with references/story-formula.md and show it to me before making anything.
After I approve: create the project in <project folder>, use these voices: <TTS / files>, music <file> at -25 dB,
hide the mascot in at least 2 places, do the stills QA with references/qa-checklist.md, then render and give me out/final.mp4.
```
