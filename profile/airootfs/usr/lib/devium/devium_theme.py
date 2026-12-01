#!/usr/bin/env python3
"""Share your look as one file, and use somebody else's.

  devium_theme.py export FILE.devium-theme     save your accent colour, icon colour, look tweaks and wallpaper
  devium_theme.py import FILE.devium-theme     use a look file (your current look is kept in ~/.config/devium/look-backup)
  devium_theme.py show FILE.devium-theme       say what is inside

A look file is a zip with a small theme.json (and your wallpaper picture, if you chose one yourself). It holds no
passwords or personal files. Devium Tools > Look > Share your look uses this.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HOME = os.path.expanduser("~")
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "devium")
DATA = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share")), "devium")
sys.path.insert(0, "/usr/lib/devium")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def read(name, default=""):
    try:
        return open(os.path.join(CONFIG, name)).read().strip()
    except OSError:
        return default


def write(name, text):
    os.makedirs(CONFIG, exist_ok=True)
    with open(os.path.join(CONFIG, name), "w") as f:
        f.write(text.strip() + "\n")


def current_look():
    look = {"devium_look": 1, "name": "", "accent": read("accent").split(), "icon_colour": read("icon-colour", "follow"),
            "webapp_icons": read("webapp-icons", "tile"), "tweaks": [], "wallpaper": ""}
    try:
        state = json.load(open(os.path.join(CONFIG, "tweaks.json")))
        look["tweaks"] = sorted(k for k, v in state.items() if v)
    except (OSError, ValueError):
        pass
    try:
        wp = json.load(open(os.path.join(CONFIG, "wallpapers.json"))).get("home")
        if wp and os.path.isfile(wp):
            look["wallpaper"] = wp
    except (OSError, ValueError):
        pass
    return look


def export(path):
    look = current_look()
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
    print(f"Look: {look.get('name') or '(no name)'}  accent: {' '.join(look.get('accent') or []) or 'default'}  "
          f"icons: {look.get('icon_colour')}  tweaks: {len(look.get('tweaks') or [])}  "
          f"wallpaper: {'yes' if look.get('wallpaper') else 'no'}")


def apply_look(path):
    look = load(path)
    # keep today's look so it can be put back
    os.makedirs(os.path.join(CONFIG, "look-backup"), exist_ok=True)
    with open(os.path.join(CONFIG, "look-backup", time.strftime("%Y%m%d-%H%M%S") + ".json"), "w") as f:
        json.dump(current_look(), f, indent=1)
    acc = [c for c in (look.get("accent") or []) if isinstance(c, str) and HEX.match(c)]
    if len(acc) == 2:
        write("accent", " ".join(acc))
    ic = look.get("icon_colour", "follow")
    if ic == "follow" or (isinstance(ic, str) and len(ic.split()) == 2 and all(HEX.match(x) for x in ic.split())):
        write("icon-colour", ic)
    if look.get("webapp_icons") in ("tile", "favicon", "off"):
        write("webapp-icons", look["webapp_icons"])
    tweaks = [t for t in (look.get("tweaks") or []) if isinstance(t, str) and re.fullmatch(r"[a-z0-9-]+", t)]
    if tweaks:    # only turns on what the look uses (the engine skips what this desktop doesn't have)
        subprocess.run(["python3", "/usr/lib/devium/look_tweaks.py", "set"] + [f"{t}=on" for t in tweaks],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    arc = look.get("wallpaper")
    if arc and re.fullmatch(r"wallpaper\.(jpg|jpeg|png|webp)", arc):
        out = os.path.join(DATA, "imported-looks")
        os.makedirs(out, exist_ok=True)
        with zipfile.ZipFile(path) as z:
            dest = os.path.join(out, arc)
            with z.open(arc) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
        subprocess.run(["devium-wallpaper", "home", dest], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    # recolour the apps and icons to the new accent
    if len(acc) == 2:
        try:
            from PyQt6.QtWidgets import QApplication
            app = QApplication.instance() or QApplication([])
            import tools_extra
            tools_extra.apply_accent(acc[0], acc[1], login_screen=False)
        except Exception:
            pass
    subprocess.run(["python3", "/usr/lib/devium/devium_icons.py", "all"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=120)
    print("Done: the look is applied. Log out and back in to see all of it.")


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("export", "import", "show"):
        print(__doc__.strip())
        return 1
    {"export": export, "import": apply_look, "show": show}[a[0]](a[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
