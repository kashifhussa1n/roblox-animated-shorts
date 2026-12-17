# Roblox Animated Shorts

Give Claude a story idea. It writes the script, builds the characters and sets in **Blender**, animates, adds lip-sync, sound and captions, and renders a finished vertical Short.

## See what you get

<img src="media/demo.gif" width="270" alt="A Short made with this skill">

### Side by side with a reference channel

<img src="media/comparison.jpg" width="900" alt="Frames from this skill compared with frames from Gneef">

<sub>Bottom row: frames from <a href="https://www.youtube.com/@Gneef">Gneef</a>, shown for comparison only. All rights belong to the creator. Not affiliated with Gneef or Roblox.</sub>

## What's inside
- Script writer (see `references/script-playbook.md`)
- Blocky character rigs with changing faces and lip-sync
- Town and interior sets, camera shots, SFX and music mix
- One-word captions, 1080x1920 MP4

## What it runs on
- **Renders in Blender**
- Python 3.10+ for the pipeline
- FFmpeg for encoding

## How to use it

1. Download this repo (**Code > Download ZIP**, or `git clone`).
2. Open the folder in [Claude Code](https://claude.com/claude-code), or copy it into `.claude/skills/roblox-animated-shorts/` in your own project.
3. Run the setup:
```bash
python pipeline/doctor.py
```
4. Ask Claude something like:
> Make a Roblox-style Short: in this town, every time you lie, you shrink.

It's a whole kit and not a single prompt file: the code, rules and lessons ship together, so your Claude starts from a pipeline that has already made videos.

## License

Code and docs are [MIT](LICENSE). Sample media, reference frames and third-party assets belong to their respective owners and are not covered by it.
