"""Which desktop is this? More than one can be installed (Devium Tools > Desktops), so the one you are logged in to counts."""
import json
import os
import shutil
import subprocess

NAMES = {"kde": "KDE Plasma", "xfce": "Xfce", "gnome": "GNOME", "cinnamon": "Cinnamon", "mate": "MATE", "lxqt": "LXQt"}
SUPPORTED = ("kde", "xfce")      # what Devium is made for
PROGRAMS = {"kde": "plasmashell", "xfce": "xfce4-session", "hypr": "Hyprland", "gnome": "gnome-shell", "cinnamon": "cinnamon-session",
            "mate": "mate-session", "lxqt": "lxqt-session"}


def installed(which):
    return shutil.which(PROGRAMS[which]) is not None


def current():
    """kde, xfce, hypr, gnome, cinnamon, mate, lxqt or other"""
    says = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    for d in PROGRAMS:
        if d in says:
            return d
    return next((d for d in PROGRAMS if installed(d)), "other")      # no session (a test, a login over the network)


def off():
    """On GNOME, Cinnamon, MATE or LXQt everything that may break there is switched off. Nothing is removed: in KDE Plasma and
    Xfce it is all there."""
    says = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    if not says:      # a small helper in the background: what the last login was (desktop-look)
        try:
            with open(os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "devium", "desktop-look.json")) as f:
                return json.load(f).get("now") == "other"
        except (OSError, ValueError, AttributeError):
            return False
    return any(d in says for d in NAMES if d not in SUPPORTED)


def only_here(name=""):
    """Stops here on a desktop where NAME is switched off."""
    if off():
        subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), "only-here"), name])
        raise SystemExit(0)
