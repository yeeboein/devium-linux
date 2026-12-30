#!/usr/bin/env python3
"""Devium look: everything in Devium Tools > Make it yours, kept in one place so it can be undone, shared and switched.

  devium-look                     what your look is made of
  devium-look undo | redo         take back your last change to how Devium looks, or do it again
  devium-look history             the changes you can take back
  devium-look code [parts]        your design as a short code to send to a friend. Parts: all, or some like colours,dock,lock,boot,menu
  devium-look use CODE [only=a,b] use somebody's code, or only some parts of it (devium-look undo takes the desktop back)
  devium-look daynight on|off     one look by day and another by night
  devium-look reapply             put your choices back (Devium runs this after Devium Configure and updates)

A look is the accent and icon colours, light or dark, tweaks, dock, icon shape, folder colours, window buttons, pointer,
fonts, terminal colours, sounds and the wallpaper. A design code can also have your lock screen, boot screen and boot menu in it (look_screens.py).
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zlib

LIB = os.path.dirname(os.path.abspath(__file__))
if LIB not in sys.path:
    sys.path.insert(0, LIB)
import dock_options      # noqa: E402
import this_desktop      # noqa: E402

HOME = os.path.expanduser("~")
CFG = os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config"))
CONFIG = os.path.join(CFG, "devium")
DATA = os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share"))
STUDIO = os.path.join(CONFIG, "studio.json")
HISTORY = os.path.join(CONFIG, "look-history.json")
DAYNIGHT = os.path.join(CONFIG, "daynight.json")
NOW = this_desktop.current()
KDE, XFCE, HYPR = NOW == "kde", NOW == "xfce", NOW == "hypr"
DESKTOP = NOW if KDE or XFCE or HYPR else "other"
DEFAULT_ACCENT = ["#8fb4d8", "#b4b8e0"]
HEX = re.compile(r"#[0-9a-fA-F]{6}")
NAME = re.compile(r"[\w .+-]{1,60}")
BUSY = "DEVIUM_LOOK_BUSY"      # set while a whole look is being applied: only the whole thing can be undone, not each step


# ----------------------------------------------------------------- small helpers
def run(cmd, timeout=120):
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def out(cmd):
    r = run(cmd, 15)
    return r.stdout.strip() if r and r.returncode == 0 else ""


def load(path, default):
    try:
        v = json.load(open(path))
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


def store(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(value, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def word(name, default=""):
    try:
        return open(os.path.join(CONFIG, name)).read().strip() or default
    except OSError:
        return default


def write_word(name, text):
    os.makedirs(CONFIG, exist_ok=True)
    with open(os.path.join(CONFIG, name), "w") as f:
        f.write(text.strip() + "\n")


def colour(v):
    return v.lower() if isinstance(v, str) and HEX.fullmatch(v) else None


def pair(v):
    c = [colour(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == 2 else []
    return c if len(c) == 2 and all(c) else None


def choice(v, options):
    return v if isinstance(v, str) and v in options else None


def number(v, low, high):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not -1e9 < v < 1e9:      # also refuses "not a number"
        return None
    return min(max(int(v), low), high)


# ----------------------------------------------------------------- the parts
SHAPES = ("rounded", "circle", "squircle", "square", "none")


def clean_part(key, v):
    """One part of a look, with every value checked (looks can come from other people). None = Devium's normal one."""
    if key == "shape":
        return choice(v, SHAPES[1:])
    if key == "folders":
        good = {k: pair(c) for k, c in v.items() if re.fullmatch(r"[a-z-]{1,40}", str(k)) and pair(c)} if isinstance(v, dict) else {}
        return good or None
    if key == "windows" and isinstance(v, dict):
        import look_windows
        return look_windows.clean(v)
    if key == "pointer" and isinstance(v, dict):
        import look_pointer
        return look_pointer.clean(v)
    if key == "fonts" and isinstance(v, dict):
        ui, mono = (x if isinstance(x, str) and NAME.fullmatch(x) else "" for x in (v.get("ui"), v.get("mono")))
        size = number(v.get("size"), 7, 18)
        return {"ui": ui, "mono": mono, "size": size or 10} if ui or mono or size else None
    if key == "terminal":
        import look_terminal
        return choice(v, look_terminal.THEMES)
    if key == "sounds":
        import look_sounds
        return choice(v, look_sounds.PACKS)
    if key == "dock_extras" and isinstance(v, dict):
        import devium_dock
        return devium_dock.clean_extras(v)
    if key == "dots" and isinstance(v, dict):
        import devium_dots
        return devium_dots.clean(v)
    if key == "layout" and isinstance(v, dict):
        import devium_layout
        return devium_layout.clean(v)
    return None


PART_KEYS = ("shape", "folders", "windows", "pointer", "fonts", "terminal", "sounds", "dock_extras", "dots", "layout")


def parts():
    s = load(STUDIO, {})
    return {k: c for k in PART_KEYS if (c := clean_part(k, s.get(k))) is not None}


def part(key):
    return parts().get(key)


def save_part(key, value):
    s = load(STUDIO, {})
    if value is None:
        s.pop(key, None)
    else:
        s[key] = value
    store(STUDIO, s)


def apply_part(key, value):
    """Use one part now. Returns None if it worked, or a sentence saying why it didn't."""
    if key in ("shape", "folders"):
        run(["python3", os.path.join(LIB, "devium_icons.py"), "all"])
    elif key == "windows":
        import look_windows
        return look_windows.apply(value)
    elif key == "pointer":
        import look_pointer
        return look_pointer.apply(value)
    elif key == "fonts":
        import look_fonts
        return look_fonts.apply(value)
    elif key == "terminal":
        import look_terminal
        return look_terminal.apply(value)
    elif key == "sounds":
        import look_sounds
        return look_sounds.apply(value)
    elif key == "dock_extras":
        import devium_dock
        devium_dock.apply_extras()
    elif key == "layout" and KDE:
        import devium_layout
        return devium_layout.apply(value)
    return None


NAMES = {"shape": "Icon shape", "folders": "Folder colours", "windows": "Window buttons and corners", "pointer": "Pointer",
         "fonts": "Fonts", "terminal": "Terminal colours", "sounds": "Sounds", "dock_extras": "Dock", "dots": "Microphone and camera dots",
         "layout": "Layout"}


def set_part(key, value):
    """Change one part (what the buttons in Devium Tools use): remembers the look before, so it can be undone."""
    value = clean_part(key, value)
    if value == part(key):
        return apply_part(key, value)
    remember(NAMES[key])
    before = part(key)
    save_part(key, value)
    problem = apply_part(key, value)
    if problem:
        save_part(key, before)
    return problem


# ----------------------------------------------------------------- light or dark
def kde_get(file, group, key):
    return out(["kreadconfig6", "--file", file, "--group", group, "--key", key])


def mode():
    """{scheme, icons}: the colour scheme (KDE) or GTK theme, and the icon theme."""
    if KDE:
        return {"scheme": kde_get("kdeglobals", "General", "ColorScheme") or "Devium",
                "icons": kde_get("kdeglobals", "Icons", "Theme") or "Devium-Dark"}
    if XFCE:
        q = lambda p: out(["xfconf-query", "-c", "xsettings", "-p", p])
        return {"scheme": q("/Net/ThemeName") or "Adwaita-dark", "icons": q("/Net/IconThemeName") or "Devium-Dark"}
    if HYPR:
        q = lambda k: out(["gsettings", "get", "org.gnome.desktop.interface", k]).strip("'")
        return {"scheme": q("gtk-theme") or "Adwaita-dark", "icons": q("icon-theme") or "Devium-Dark"}
    return {}


def turned(light):
    """The light or dark version of what is in use now."""
    now = mode()
    plain = now.get("icons", "").lower().startswith(("breeze", "adwaita", "papirus"))
    icons = {"breeze": ("breeze", "breeze-dark"), "adwaita": ("Adwaita", "Adwaita"), "papirus": ("Papirus-Light", "Papirus-Dark")}
    i = next((v for k, v in icons.items() if now.get("icons", "").lower().startswith(k)), ("Devium", "Devium-Dark"))
    if KDE:
        breeze = plain and now["scheme"].startswith("Breeze")
        s = ("BreezeLight", "BreezeDark") if breeze else ("DeviumLight", now["scheme"] if now["scheme"] in ("DeviumDark", "DeviumBlack") else "Devium")
    else:
        s = ("Adwaita", "Adwaita-dark")
    return {"scheme": s[0 if light else 1], "icons": i[0 if light else 1]}


def installed(kind, name):
    roots = [DATA] + os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    rel = {"scheme": f"color-schemes/{name}.colors", "gtk": f"themes/{name}", "icons": f"icons/{name}/index.theme"}[kind]
    return name in ("Adwaita", "Adwaita-dark") and kind == "gtk" or any(os.path.exists(os.path.join(r, rel)) for r in roots)


def tell_apps():
    """KDE tells open apps about a new accent before it has saved it, so they show the one before. Tell them again."""
    for tool in ("dbus-send", "gdbus"):
        if shutil.which(tool):
            break
    else:
        return
    run([tool, "--type=signal", "/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange", "int32:0", "int32:0"] if tool == "dbus-send" else
        [tool, "emit", "--session", "--object-path", "/KGlobalSettings", "--signal", "org.kde.KGlobalSettings.notifyChange", "0", "0"])


def set_mode(m):
    scheme, icons = m.get("scheme", ""), m.get("icons", "")
    if KDE:
        if installed("scheme", scheme):
            run(["plasma-apply-colorscheme", scheme])
            run(["plasma-apply-colorscheme", "--accent-color", accent()[0]])
            tell_apps()
            import devium_dock
            if devium_dock.current()["id"] == "original":
                run(["plasma-apply-desktoptheme", "breeze-light" if "Light" in scheme else "breeze-dark"])
        if installed("icons", icons):
            r = run(["/usr/lib/plasma-changeicons", icons])
            if r is None or r.returncode:
                run(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "Icons", "--key", "Theme", icons])
    elif XFCE:
        if installed("gtk", scheme):
            run(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-n", "-t", "string", "-s", scheme])
        if installed("icons", icons):
            run(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName", "-n", "-t", "string", "-s", icons])
    elif HYPR:
        if installed("gtk", scheme):
            gtk_setting("gtk-theme-name", scheme)
            gtk_setting("gtk-application-prefer-dark-theme", "1" if "dark" in scheme.lower() else "0")
            run(["gsettings", "set", "org.gnome.desktop.interface", "gtk-theme", scheme])
            run(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme",
                 "prefer-dark" if "dark" in scheme.lower() else "prefer-light"])
        if installed("icons", icons):
            gtk_setting("gtk-icon-theme-name", icons)
            run(["gsettings", "set", "org.gnome.desktop.interface", "icon-theme", icons])


def gtk_setting(key, value):
    """GTK's settings.ini, for desktops without a settings service. None takes the line out."""
    for d in ("gtk-3.0", "gtk-4.0"):
        path = os.path.join(CFG, d, "settings.ini")
        try:
            lines = open(path).read().splitlines()
        except OSError:
            lines = []
        lines = [l for l in lines if l.split("=")[0].strip() != key]
        if "[Settings]" not in lines:
            lines.insert(0, "[Settings]")
        if value is not None:
            lines.insert(lines.index("[Settings]") + 1, f"{key}={value}")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------- a whole look
def accent():
    return pair(word("accent").split()[:2]) or list(DEFAULT_ACCENT)


def tweaks_on():
    return sorted(k for k, v in load(os.path.join(CONFIG, "tweaks.json"), {}).items() if v)


def wallpaper():
    """Your own desktop picture, or "" for Devium's."""
    p = load(os.path.join(CONFIG, "wallpapers.json"), {}).get("home")
    return p if isinstance(p, str) and os.path.isfile(p) else ""


def current_look():
    look = {"desktop": DESKTOP, "accent": accent(), "icon_colour": word("icon-colour", "follow").lower(),
            "webapp_icons": word("webapp-icons", "tile"), "tweaks": tweaks_on(), "mode": mode(), "wallpaper": wallpaper()}
    if KDE:
        import devium_dock
        look["dock"] = devium_dock.current()
    look.update(parts())
    return look


def clean_look(look):
    """A look from a code or a file, with every value checked."""
    if not isinstance(look, dict):
        return {}
    good = {"desktop": choice(look.get("desktop"), ("kde", "xfce", "hypr", "other")) or "other"}
    if pair(look.get("accent")):
        good["accent"] = pair(look["accent"])
    ic = look.get("icon_colour")
    if ic == "follow" or isinstance(ic, str) and pair(ic.split()):
        good["icon_colour"] = ic.lower()
    if choice(look.get("webapp_icons"), ("tile", "favicon", "off")):
        good["webapp_icons"] = look["webapp_icons"]
    if isinstance(look.get("tweaks"), list):
        good["tweaks"] = sorted({t for t in look["tweaks"][:200] if isinstance(t, str) and re.fullmatch(r"[a-z0-9-]{1,40}", t)})
    m = look.get("mode")
    if isinstance(m, dict):
        good["mode"] = {k: m[k] for k in ("scheme", "icons") if isinstance(m.get(k), str) and NAME.fullmatch(m[k])}
    if isinstance(look.get("dock"), dict):
        import devium_dock
        d = look["dock"]
        d = devium_dock.ORIGINAL if d.get("id") == "original" else devium_dock.clean(d)
        if d:
            good["dock"] = d
    if isinstance(look.get("wallpaper"), str) and (not look["wallpaper"] or os.path.isfile(look["wallpaper"])):
        good["wallpaper"] = look["wallpaper"]
    for k in PART_KEYS:
        v = clean_part(k, look.get(k))
        if v is not None:
            good[k] = v
    return good


def apply_look(look, whole=True):
    """Change what is different, and only that. whole: parts the look doesn't have go back to normal (a list: only these parts)."""
    full = lambda k: whole is True or bool(whole) and k in whole
    now = current_look()
    before = os.environ.get(BUSY)
    os.environ[BUSY] = "1"
    try:
        same = look.get("desktop", DESKTOP) == DESKTOP      # a look from another desktop: its dock and theme names mean nothing here
        changed = lambda k: k in look and look[k] != now.get(k)
        icons = False
        if changed("icon_colour"):
            write_word("icon-colour", look["icon_colour"])
            icons = True
        if changed("webapp_icons"):
            write_word("webapp-icons", look["webapp_icons"])
            icons = True
        for k in PART_KEYS:      # saved first, so everything below already draws with them
            if (k in look or full(k)) and look.get(k) != now.get(k):
                save_part(k, look.get(k))
        if changed("tweaks"):
            want, have = set(look["tweaks"]), set(now["tweaks"])
            pairs = [f"{t}=off" for t in sorted(have - want)] + [f"{t}=on" for t in sorted(want - have)]
            run(["python3", os.path.join(LIB, "look_tweaks.py"), "set"] + pairs)
        if same and changed("mode"):
            set_mode({**now["mode"], **look["mode"]})
        if same and KDE and changed("dock"):
            import devium_dock
            devium_dock.apply(look["dock"])
            if look.get("layout"):      # the dock took its place: put the layout back
                now["layout"] = None
        accent_changed = changed("accent")
        if accent_changed:
            import tools_extra
            tools_extra.apply_accent(look["accent"][0], look["accent"][1], login_screen=False)      # draws the icons too
        for k in PART_KEYS:
            if (k in look or full(k)) and look.get(k) != now.get(k):
                if k in ("shape", "folders"):
                    icons = True
                else:
                    apply_part(k, look.get(k))
        if same and changed("mode") and not accent_changed:
            refresh_accent()
        if icons and not accent_changed:
            run(["python3", os.path.join(LIB, "devium_icons.py"), "all"])
        if changed("wallpaper"):
            run(["devium-wallpaper", "home", look["wallpaper"] or "default"])
    finally:
        if before is None:
            os.environ.pop(BUSY, None)


def refresh_accent():
    """The accent colour (or light and dark) changed: draw the parts that use it again."""
    p = parts()
    for k in ("windows", "pointer", "terminal"):
        if k in p and (k != "terminal" or p[k] == "accent"):
            apply_part(k, p[k])


def login():
    """At every login: the right look for this time of day, and title bars that match the colour scheme."""
    tick()
    if part("windows") and not HYPR:
        apply_part("windows", part("windows"))


def reapply():
    for k, v in parts().items():
        if k not in ("shape", "folders", "layout"):      # Plasma keeps the layout itself; the icons are drawn at every login anyway
            apply_part(k, v)
    import look_tweaks      # Devium Configure picks a terminal profile again: the see-through and big text go on yours
    on = tweaks_on()
    if shutil.which("konsole"):
        for t, f in (("term-glass", look_tweaks.konsole_glass), ("term-font", look_tweaks.konsole_font)):
            if t in on:
                f(True)


# ----------------------------------------------------------------- undo and redo
def remember(what):
    """Keep the look as it is now. Called just before something changes it."""
    if os.environ.get(BUSY):
        return
    try:
        h, look = load(HISTORY, {}), current_look()
        undo = h.get("undo", [])
        if undo and undo[-1]["look"] == look:
            undo.pop()
        undo.append({"what": what, "when": int(time.time()), "look": look})
        store(HISTORY, {"undo": undo[-25:], "redo": []})
    except Exception as e:      # never let the history stop the change itself
        print(f"devium-look: could not remember the look before this change ({e})", file=sys.stderr)


def step(back=True):
    """Undo (or redo) one change. Returns what it was, or None when there is nothing."""
    h, now = load(HISTORY, {}), current_look()
    a, b = ("undo", "redo") if back else ("redo", "undo")
    pile, other = h.get(a, []), h.get(b, [])
    while pile and pile[-1]["look"] == now:      # nothing changed after this one was kept
        pile.pop()
    if not pile:
        store(HISTORY, {a: pile, b: other})
        return None
    item = pile.pop()
    other.append({"what": item["what"], "when": item["when"], "look": now})
    store(HISTORY, {a: pile, b: other[-25:]})
    apply_look(item["look"])
    return item["what"]


def ago(when):
    t = time.localtime(when)
    clock = time.strftime("%I:%M %p", t).lstrip("0")
    return clock if time.strftime("%F", t) == time.strftime("%F") else time.strftime("%d %b, ", t).lstrip("0") + clock


# ----------------------------------------------------------------- look codes
# what you can leave out of a code, or not take from somebody else's: key -> (what it's called, the parts of a look)
GROUPS = {"colours": ("Colours, light or dark", ("accent", "icon_colour", "mode")), "dock": ("Dock", ("dock", "dock_extras")), "layout": ("Layout: bars and desktop widgets", ("layout",)),
          "icons": ("Icon shape and folder colours", ("shape", "folders", "webapp_icons")), "windows": ("Window buttons and corners", ("windows",)), "pointer": ("Pointer", ("pointer",)),
          "fonts": ("Fonts", ("fonts",)), "terminal": ("Terminal colours", ("terminal",)), "sounds": ("Sounds", ("sounds",)), "dots": ("Microphone and camera dots", ("dots",)),
          "tweaks": ("Tweaks", ("tweaks",)), "lock": ("Lock screen", ("lock",)), "boot": ("Boot screen", ("boot",)), "menu": ("Boot menu", ("menu",))}
SCREENS = ("lock", "boot", "menu")


def in_look(look):
    """The groups that are in this look."""
    if look.get("only"):
        return [g for g in GROUPS if g in look["only"]]
    return [g for g, (_n, keys) in GROUPS.items() if g not in SCREENS or look.get(g)]


def yours():
    """The groups you could share now: your designs only if you made one."""
    import look_screens
    look = current_look()
    return [g for g, (_n, keys) in GROUPS.items() if (look_screens.mine(g) if g in SCREENS else any(look.get(k) not in (None, [], {}) for k in keys))]


def only(look, groups):
    """The look with just these groups in it."""
    keep = {k for g in groups for k in GROUPS[g][1]} | {"desktop"}
    return {**{k: v for k, v in look.items() if k in keep}, "only": [g for g in GROUPS if g in groups]}


def make_code(look=None, groups=None):
    """Your look as text. Pictures are too big for a code, so your own wallpaper and start button stay out of it.
    groups: only these parts (GROUPS); without it everything except your lock screen, boot screen and boot menu."""
    look = dict(look or current_look())
    if groups is not None:
        import look_screens
        for g in SCREENS:
            if g in groups and g not in look and look_screens.mine(g):
                look[g] = look_screens.to_share(g, look_screens.mine(g))
        groups = [g for g in groups if g not in SCREENS or g in look]
        look = only(look, groups)
    look.pop("wallpaper", None)
    if "dock_extras" in look:
        look["dock_extras"] = {k: v for k, v in look["dock_extras"].items() if k not in dock_options.PRIVATE}
    if look.get("icon_colour") == "follow":
        look.pop("icon_colour")
    if look.get("webapp_icons") == "tile":
        look.pop("webapp_icons")
    dock = look.get("dock")
    if dock:
        import devium_dock
        known = devium_dock.ORIGINAL if dock["id"] == "original" else next((s for s in devium_dock.STYLES if s["id"] == dock["id"]), None)
        look["dock"] = dock["id"] if known == dock else dock
    look = {k: v for k, v in look.items() if v not in ([], {}, None)}
    raw = json.dumps(look, separators=(",", ":"), sort_keys=True).encode()
    new = "only" in look
    z = zlib.compressobj(9, zlib.DEFLATED, -15, zdict=WORDS2 if new else WORDS)
    body = z.compress(raw) + z.flush()
    return ("DEVIUM2-" if new else "DEVIUM1-") + base64.urlsafe_b64encode(zlib.crc32(raw).to_bytes(4, "big")[:2] + body).decode().rstrip("=")


# words that are in most looks, so the codes get shorter. Never change this: old codes would stop working.
WORDS = (b'{"accent":["#","#"],"desktop":"kde","dock":"dark-glass","dock_extras":{"marks":"dot","spacing":2},"folders":{"documents":["#'
         b'"fonts":{"mono":"JetBrains Mono","size":10,"ui":"Noto Sans"},"icon_colour":"#","mode":{"icons":"Devium-Dark","scheme":"Devium"},'
         b'"pointer":{"colour":"accent","shape":"classic","size":24},"shape":"circle","sounds":"soft","terminal":"accent","tweaks":["",""],'
         b'"windows":{"colours":"traffic","order":"XIA","radius":12,"shape":"circle","side":"left","size":14}}')


# never change this one either. It is for the codes where you pick what is in them: they can also have your lock screen, boot screen and boot menu
WORDS2 = (b'"look":"own","colour":"#","colour2":"#","way":"down","shadow":false,"seconds":true,"face":"thin"},"line_colour":"#","motion":"breathe","ink":"#","ink2":"#","pick":"#","pick2":"#","paper":"#",'
          b'"rail":"#","buttons":false,"bottom":false,"soft":false,"back":{"bottom":"#000000","kind":"picture","picture":".png","top":"#000000"},"boot":{"menu":{"lock":{'
          b'"items":[{"align":"left","bold":false,"colour":"#ffffff","edge":7,"edge_colour":"#","font":"Noto Sans Mono","glow":90,"italic":true,"round":50,"see":40,"shape":"square","size":100,"space":20,"text":"",'
          b'"thick":8,"turn":-5,"type":"text","width":460,"x":0.5,"y":0.5},{"height":60,"type":"password"},{"type":"shape"},{"type":"clock"},{"type":"date"},{"type":"bar"},{"type":"count"},{"type":"logo"},'
          b'{"type":"menu"}]},"only":["colours","dock","layout","icons","windows","pointer","fonts","terminal","sounds","dots","tweaks","lock","boot","menu"],' + WORDS)


def read_code(code):
    """The look in a code. Raises ValueError with a plain sentence if it can't be used."""
    code = re.sub(r"\s+", "", code)
    if not code.startswith(("DEVIUM1-", "DEVIUM2-")):
        raise ValueError("That isn't a Devium design code. They start with DEVIUM1- or DEVIUM2-")
    new = code.startswith("DEVIUM2-")
    try:
        data = code[8:]
        blob = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
        z = zlib.decompressobj(-15, zdict=WORDS2 if new else WORDS)
        raw = z.decompress(blob[2:], 200000)
        if z.unconsumed_tail or zlib.crc32(raw).to_bytes(4, "big")[:2] != blob[:2]:
            raise ValueError
        look = json.loads(raw)
        if not isinstance(look, dict):
            raise ValueError
    except (ValueError, zlib.error, RecursionError):
        raise ValueError("That code is damaged. Copy all of it and try again.") from None
    if isinstance(look.get("dock"), str):
        import devium_dock
        look["dock"] = devium_dock.find(look["dock"]) or {}
    look.pop("wallpaper", None)      # files on somebody else's computer
    if isinstance(look.get("dock_extras"), dict):
        look["dock_extras"] = {k: v for k, v in look["dock_extras"].items() if k not in dock_options.PRIVATE}
    groups = [g for g in GROUPS if g in look["only"]] if isinstance(look.get("only"), list) else None
    if groups is None or "colours" in groups:
        look.setdefault("icon_colour", "follow")
    if groups is None or "icons" in groups:
        look.setdefault("webapp_icons", "tile")
    if groups is None or "tweaks" in groups:
        look.setdefault("tweaks", [])
    good = clean_look(look)
    if groups is not None:
        import look_screens
        good.update({g: look_screens.model(g).clean(look[g]) for g in SCREENS if g in groups and isinstance(look.get(g), dict)})
        good = only(good, [g for g in groups if g not in SCREENS or g in good])
    return good


def use_code(code, groups=None):
    """Use somebody's look, or only some groups of it. The boot screen and boot menu are only saved: they need your password."""
    look = read_code(code)
    if groups is not None:
        look = only(look, [g for g in groups if g in in_look(look)])
    if not look.get("only") or set(look["only"]) - set(SCREENS):
        remember("Look code")
        apply_look({k: v for k, v in look.items() if k not in ("only", *SCREENS)}, [k for g in look["only"] for k in GROUPS[g][1]] if "only" in look else True)
    import look_screens
    for g in SCREENS:
        if g in look and (why := look_screens.put(g, look[g])):
            print(why)
    return look


def describe(look):
    """A look in a few words, for lists and questions."""
    bits = ["Accent " + look["accent"][0]] if "accent" in look else []
    if "scheme" in look.get("mode", {}):
        bits.append("light" if "light" in look["mode"]["scheme"].lower() or look["mode"]["scheme"] == "Adwaita" else "dark")
    if look.get("dock"):
        bits.append(look["dock"]["name"] + " dock")
    bits += [NAMES[k].lower() for k in PART_KEYS if k in look and k != "dock_extras"]
    if look.get("tweaks"):
        bits.append(f"{len(look['tweaks'])} tweak" + ("s" if len(look["tweaks"]) > 1 else ""))
    bits += [GROUPS[g][0].lower() for g in SCREENS if look.get(g)]
    return ", ".join(bits)


# ----------------------------------------------------------------- day and night
UNITS = os.path.join(CFG, "systemd/user")


def daynight():
    d = load(DAYNIGHT, {})
    ok = lambda v, x: v if isinstance(v, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v) else x
    looks = d.get("looks") if isinstance(d.get("looks"), dict) else {}
    return {"on": bool(d.get("on")), "day": ok(d.get("day"), "07:00"), "night": ok(d.get("night"), "19:00"),
            "looks": {k: clean_look(looks[k]) for k in ("day", "night") if k in looks}, "last": d.get("last", "")}


def phase(d, now=None):
    t = now or time.strftime("%H:%M")
    a, b = d["day"], d["night"]
    return "day" if (a <= t < b if a < b else t >= a or t < b) else "night"


def set_daynight(d):
    """Save and switch it on or off. A small systemd timer wakes up twice a day; nothing runs in between."""
    if d["day"] == d["night"]:
        return "Pick two different times."
    if d["on"]:
        now = current_look()
        for k in ("day", "night"):      # nothing saved yet: what you have now, in light and in dark
            d["looks"].setdefault(k, {**now, "mode": turned(k == "day"),
                                      "tweaks": [t for t in now["tweaks"] if k == "night" or t != "pure-black"]})
    store(DAYNIGHT, d)
    timer = os.path.join(UNITS, "devium-daynight.timer")
    service = os.path.join(UNITS, "devium-daynight.service")
    if not d["on"]:
        run(["systemctl", "--user", "disable", "--now", "devium-daynight.timer"])
        for f in (timer, service):
            if os.path.exists(f):
                os.remove(f)
        run(["systemctl", "--user", "daemon-reload"])
        return None
    os.makedirs(UNITS, exist_ok=True)
    with open(service, "w") as f:
        f.write("[Unit]\nDescription=Devium: switch between your day and night look\n\n"
                "[Service]\nType=oneshot\nExecStart=/usr/bin/python3 /usr/lib/devium/look_studio.py tick\n")
    with open(timer, "w") as f:
        f.write("[Unit]\nDescription=Devium: day and night looks\n\n"
                f"[Timer]\nOnCalendar=*-*-* {d['day']}:00\nOnCalendar=*-*-* {d['night']}:00\nAccuracySec=20s\n\n"
                "[Install]\nWantedBy=timers.target\n")
    run(["systemctl", "--user", "daemon-reload"])
    run(["systemctl", "--user", "enable", "devium-daynight.timer"])
    r = run(["systemctl", "--user", "restart", "devium-daynight.timer"])
    tick()
    return None if r and r.returncode == 0 else "Saved. It switches when you log in, but the timer could not be started."


def tick(force=False):
    """Use the right look for this time of day. What you change yourself stays until the next switch."""
    d = daynight()
    p = phase(d)
    if not d["on"] or p not in d["looks"] or d["last"] == p and not force:
        return
    remember("Day and night")
    apply_look(d["looks"][p])
    d["last"] = p
    store(DAYNIGHT, d)


# ----------------------------------------------------------------- the command
def main():
    a = sys.argv[1:]
    cmd = a[0].lower() if a else ""
    if cmd in ("-h", "--help", "help"):
        print(__doc__.strip())
    elif not cmd:
        print("Your look: " + describe(current_look()))
        print("Change it in Devium Tools > Make it yours. devium-look help shows what this command can do.")
    elif cmd in ("undo", "redo"):
        what = step(cmd == "undo")
        print(f"{'Took back' if cmd == 'undo' else 'Did again'}: {what}" if what else f"Nothing to {cmd}.")
    elif cmd == "history":
        items = load(HISTORY, {}).get("undo", [])
        for i in reversed(items):
            print(f"  {ago(i['when']):>18}  {i['what']}")
        print("" if not items else "\ndevium-look undo takes back the top one." if items else "", end="\n" if items else "")
        if not items:
            print("Nothing to undo yet.")
    elif cmd == "code":
        wrong = [g for g in a[1:] if g not in GROUPS]
        if wrong:
            print(f"These are the parts: {' '.join(GROUPS)}", file=sys.stderr)
            return 1
        print(make_code(groups=a[1:] or None))
    elif cmd == "use" and len(a) > 1:
        try:
            groups = next((x[5:].split(",") for x in a if x.startswith("only=")), None)
            look = use_code("".join(x for x in a[1:] if not x.startswith("only=")), groups)
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        print("Now using: " + describe(look) + "\ndevium-look undo takes it back.")
        for g in ("boot", "menu"):
            if g in look:
                print(f"The {GROUPS[g][0].lower()} is saved. To use it: Devium Tools > Make it yours > {GROUPS[g][0]}.")
    elif cmd == "daynight" and len(a) > 1 and a[1] in ("on", "off"):
        problem = set_daynight({**daynight(), "on": a[1] == "on", "last": ""})
        print(problem or f"Day and night looks are {a[1]}.")
    elif cmd == "set" and len(a) == 3 and a[1] in PART_KEYS:      # Devium Tools > Make it yours
        problem = set_part(a[1], json.loads(a[2]))
        if problem:
            print(problem)
            return 1
    elif cmd == "accent" and len(a) > 2 and pair(a[1:3]):
        import tools_extra
        tools_extra.apply_accent(*pair(a[1:3]), login_screen="login" in a[3:])
    elif cmd == "show" and len(a) > 1 and a[1] in daynight()["looks"]:
        remember("Day and night")
        apply_look(daynight()["looks"][a[1]])
        d = load(DAYNIGHT, {})
        d["last"] = phase(daynight())      # it stays until the next switch
        store(DAYNIGHT, d)
    elif cmd == "remember" and len(a) > 1:
        remember(a[1])
    elif cmd in ("tick", "reapply", "login"):
        globals()[cmd]()
    else:
        print(__doc__.strip())
        return 1
    return 0


if __name__ == "__main__":
    this_desktop.only_here("")
    sys.exit(main())
