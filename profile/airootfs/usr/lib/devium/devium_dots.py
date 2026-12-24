"""The colours of the microphone and camera dots (Devium Tools > Make it yours > Microphone and camera dots)."""
import json
import os
import re

CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "devium")
DATA = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
NORMAL = {"mic": "#ff9f0a", "camera": "#30d158"}


def clean(v):
    """Both colours, checked. None when they are the normal ones."""
    out = {k: v[k].lower() if isinstance(v.get(k), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v[k]) else c for k, c in NORMAL.items()}
    return out if out != NORMAL else None


def colours():
    try:
        v = json.load(open(os.path.join(CONFIG, "studio.json"))).get("dots")
    except (OSError, ValueError, AttributeError):
        v = None
    return isinstance(v, dict) and clean(v) or dict(NORMAL)


def still():
    """No animations: KDE Lite or Low-RAM mode is on."""
    return os.path.isdir(os.path.join(DATA, "kdelite")) or os.path.exists(os.path.join(CONFIG, "low-ram-applied"))
