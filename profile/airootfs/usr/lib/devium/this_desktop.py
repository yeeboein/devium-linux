"""Which desktop is this? More than one can be installed (Devium Tools > Desktops), so the one you are logged in to counts."""
import os
import shutil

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
