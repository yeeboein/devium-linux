#!/usr/bin/env python3
"""Share your look as one file, and use somebody else's.

  devium_theme.py export FILE.devium-theme     save your whole look: colours, dock, tweaks, buttons, fonts, wallpaper
  devium_theme.py import FILE.devium-theme     use a look file (devium-look undo takes it back)
  devium_theme.py show FILE.devium-theme       say what is inside

A look file is a zip with a small theme.json (and your wallpaper picture, if you chose one yourself). It holds no
passwords or personal files. Devium Tools > Make it yours > Share your look uses this.
"""
import json
import os
import re
import shutil
import sys
import time
import zipfile

HOME = os.path.expanduser("~")
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "devium")
DATA = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share")), "devium")
sys.path.insert(0, "/usr/lib/devium")
import look_studio      # noqa: E402  (what a look is made of, and how to use one)


def export(path):
    look = {"devium_look": 1, **look_studio.current_look()}
    look.get("dock_extras", {}).pop("start", None)      # your own start button is a file on your computer
    look["name"] = os.path.splitext(os.path.basename(path))[0]
    look["exported"] = time.strftime("%Y-%m-%d")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        wp = look.pop("wallpaper")
        if wp:
            arc = "wallpaper" + os.path.splitext(wp)[1].lower()
            z.write(wp, arc)
            look["wallpaper"] = arc
        z.writestr("theme.json", json.dumps(look, indent=1))
    print(f"Saved your look to {path}")


def load(path):
    try:
        with zipfile.ZipFile(path) as z:
            if "theme.json" not in z.namelist():
                raise SystemExit("That isn't a Devium look file.")
            look = json.loads(z.read("theme.json"))
    except (zipfile.BadZipFile, OSError, ValueError):
        raise SystemExit("That isn't a Devium look file.")
    if not isinstance(look, dict) or look.get("devium_look") != 1:
        raise SystemExit("That isn't a Devium look file (or it is from a newer Devium).")
    return look


def show(path):
    look = load(path)
    good = look_studio.clean_look(look)
    print(f"Look: {look.get('name') or '(no name)'}: {look_studio.describe(good)}, "
          f"{'its own wallpaper' if look.get('wallpaper') else 'no wallpaper'}")


def apply_look(path):
    raw = load(path)
    look = look_studio.clean_look({**raw, "wallpaper": None})
    arc = raw.get("wallpaper")
    if isinstance(arc, str) and re.fullmatch(r"wallpaper\.(jpg|jpeg|png|webp)", arc):
        folder = os.path.join(DATA, "imported-looks")
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, arc)
        with zipfile.ZipFile(path) as z:
            if z.getinfo(arc).file_size > 60_000_000:
                raise SystemExit("The wallpaper in that look is too big.")
            with z.open(arc) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
        look["wallpaper"] = dest
    look_studio.remember("Look file")
    # looks saved before gamma3 only know colours, tweaks and the wallpaper: they leave the rest alone
    look_studio.apply_look(look, whole="mode" in raw)
    print("Done: the look is applied. Undo is in Devium Tools > Make it yours. Log out and back in to see all of it.")


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("export", "import", "show"):
        print(__doc__.strip())
        return 1
    {"export": export, "import": apply_look, "show": show}[a[0]](a[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
