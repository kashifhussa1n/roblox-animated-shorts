"""Shared helpers for the pipeline scripts: locate Blender / ffmpeg, read project.json, fonts."""
import json, os, shutil, sys, glob

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(SKILL_DIR, 'engine')
TEX = os.environ.get('RSS_TEX', os.path.join(SKILL_DIR, 'assets', 'tex'))

DEFAULT_CONFIG = {
    "title": "Untitled short",
    "fps": 30,
    "speakers": {"N": {"name": "Narrator", "pitch": 1.0, "tempo": 1.0, "caption_color": "#FFFFFF"}},
    "voice": {"narration": "", "clips": {}},
    "music": {"file": "", "db": -25, "fade_out": 2.0},
    "captions": {"font": "", "size": 118, "y": 1400, "label_y": 250, "numbers": True},
    "labels": [],
    "sfx": [],
    "render": {"workers": 2},
}


def blender_exe():
    cands = [os.environ.get('RSS_BLENDER', ''), shutil.which('blender') or '']
    if sys.platform == 'win32':
        for root in (r'C:\Program Files\Blender Foundation',):
            cands += sorted(glob.glob(os.path.join(root, '*', 'blender.exe')), reverse=True) + [os.path.join(root, 'blender.exe')]
    elif sys.platform == 'darwin':
        cands.append('/Applications/Blender.app/Contents/MacOS/Blender')
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


def tool(name):
    return shutil.which(name)


def load_project(project):
    p = os.path.join(project, 'project.json')
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(p):
        user = json.load(open(p, encoding='utf-8'))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def beats(project):
    return json.load(open(os.path.join(project, 'beats.json'), encoding='utf-8'))


FONT_DIRS = [d for d in os.environ.get('RSS_FONT_DIRS', '').split(os.pathsep) if d] + [
    os.path.join(SKILL_DIR, 'assets', 'fonts'), r'C:\Windows\Fonts', os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts'),
    '/Library/Fonts', '/System/Library/Fonts/Supplemental', os.path.expanduser('~/Library/Fonts'),
    '/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/truetype', os.path.expanduser('~/.fonts')]
TITLE_FILES = [os.environ.get('RSS_TITLE_FONT', ''), 'Artegra Soft Black.ttf', 'LilitaOne-Regular.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSans-Bold.ttf']


def title_font():
    """(file path, directory) of the bold caption font, or (None, None)"""
    for f in TITLE_FILES:
        if not f:
            continue
        if os.path.isabs(f) and os.path.exists(f):
            return f, os.path.dirname(f)
        for d in FONT_DIRS:
            p = os.path.join(d, f)
            if os.path.exists(p):
                return p, d
    return None, None


def font_family(path):
    """family name libass needs (e.g. 'Artegra Soft Black.ttf' -> 'ArtegraSoft-Black' postscript or family)"""
    try:
        from PIL import ImageFont
        fam, style = ImageFont.truetype(path, 20).getname()
        return fam if style in ('Regular', 'Normal', '') else f'{fam} {style}'.strip()
    except Exception:
        return os.path.splitext(os.path.basename(path))[0]
