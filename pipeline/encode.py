"""Frames + mix + burned captions -> out/<name>.mp4 (1080x1920, H.264 yuv420p, AAC 48k: plays on TikTok/Reels/Shorts).
Usage: python pipeline/encode.py <project> [--name final] [--nomusic] [--nocaptions]"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import title_font

proj = os.path.abspath(sys.argv[1])
name = sys.argv[sys.argv.index('--name') + 1] if '--name' in sys.argv else 'final'
frames = os.path.join(proj, 'renders', 'frames'); outd = os.path.join(proj, 'out')
audio = os.path.join(outd, 'mix_nomusic.wav' if '--nomusic' in sys.argv else 'mix.wav')
if not os.path.exists(audio):
    audio = os.path.join(outd, 'mix_nomusic.wav')
ass = os.path.join(outd, 'captions.ass')
vf = ['scale=1080:1920:flags=lanczos']
if '--nocaptions' not in sys.argv and os.path.exists(ass):
    esc = lambda p: p.replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
    _, fdir = title_font()
    vf.append(f"ass='{esc(ass)}'" + (f":fontsdir='{esc(fdir)}'" if fdir else ''))
dst = os.path.join(outd, f'{name}.mp4')
cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', os.path.join(frames, '%04d.png'), '-i', audio,
       '-vf', ','.join(vf), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
       '-ar', '48000', '-movflags', '+faststart', '-shortest', dst]
r = subprocess.run(cmd)
if r.returncode:
    sys.exit('ffmpeg failed (if it mentions fonts: set RSS_TITLE_FONT / RSS_FONT_DIRS, or use --nocaptions)')
info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,width,height', '-of', 'json', dst],
                                 capture_output=True, text=True).stdout)
print(dst, round(float(info['format']['duration']), 2), 's', [(s.get('codec_name'), s.get('width'), s.get('height')) for s in info['streams']])
