#!/usr/bin/env python3
"""Devium icons that follow you:

  devium_icons.py all        both of the below (what Devium runs after you change the accent colour, and at login)
  devium_icons.py accent     the Devium app icons use your accent colour (Devium Tools > Make it yours) instead of the blue
  devium_icons.py apps       the icons you changed yourself (Devium Tools > Make it yours > App icons)
  devium_icons.py newapps    look for new apps and give them a Devium icon (runs when an app is installed; auto_icons.py)
  devium_icons.py webapps [-v]  websites installed as apps (Brave, Chrome, Chromium... "Install as app") get their
                             favicon on the Devium gradient (or just the favicon, or left alone: Devium Tools > Make it yours).
                             -v says what it found and wrote

Everything is written to your own folders (~/.local/share/icons), never to the system. Undo: pick the Devium blue again;
for website icons choose "Leave as the browser made them" (the browser's own pictures are kept and put back).
"""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from urllib.parse import urlparse

HOME = os.path.expanduser("~")
DATA = os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local/share"))
CONFIG = os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config"))
SYS_ICONS = os.environ.get("DEVIUM_SYS_ICONS", "/usr/share/icons")
THEMES = ("Devium", "Devium-Dark")
DEFAULT = ("#8fb4d8", "#b4b8e0")
MARK = ".devium-managed"          # in a folder we created: it is safe for us to rebuild it
WEB_DIR = "256x256/apps"     # beta19.5 only: cleaned up by web_icons()


def accent():
    try:
        a, b = open(os.path.join(CONFIG, "devium", "accent")).read().split()[:2]
        if re.fullmatch(r"#[0-9a-fA-F]{6}", a) and re.fullmatch(r"#[0-9a-fA-F]{6}", b):
            return a.lower(), b.lower()
    except (OSError, ValueError):
        pass
    return DEFAULT


def icon_colours():
    """The colours of the icon tiles: their own choice (Devium Tools > Make it yours > App icon colour), else the accent."""
    try:
        text = open(os.path.join(CONFIG, "devium", "icon-colour")).read().split()
        if len(text) == 2 and all(re.fullmatch(r"#[0-9a-fA-F]{6}", x) for x in text):
            return text[0].lower(), text[1].lower()
    except OSError:
        pass
    return accent()


def studio(key, default):
    """What was picked in Devium Tools > Make it yours."""
    try:
        v = json.load(open(os.path.join(CONFIG, "devium", "studio.json"))).get(key)
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError, AttributeError):
        return default


# the edge of a squircle (a superellipse) in the 64 x 64 icon
SQUIRCLE = ("M32 4C10.5 4 4 10.5 4 32S10.5 60 32 60 60 53.5 60 32 53.5 4 32 4z")
TILE = re.compile(r'<rect x="4" y="4" width="56" height="56" rx="14" ry="14" fill="url\(#g\)"/>'
                  r'<rect x="4.5" y="4.5" width="55" height="55" rx="13.5" ry="13.5"([^>]*)/>')


def shaped(svg, shape):
    """A Devium icon with another tile: circle, squircle, square, or none (just the logo, in the gradient)."""
    m = TILE.search(svg)
    if not m or shape not in ("circle", "squircle", "square", "none"):
        return svg
    edge = m[1]
    if shape == "circle":
        new = f'<circle cx="32" cy="32" r="28" fill="url(#g)"/><circle cx="32" cy="32" r="27.5"{edge}/>'
    elif shape == "squircle":
        new = f'<path d="{SQUIRCLE}" fill="url(#g)"/><path d="{SQUIRCLE}"{edge}/>'
    elif shape == "square":
        new = f'<rect x="4" y="4" width="56" height="56" rx="3" fill="url(#g)"/><rect x="4.5" y="4.5" width="55" height="55" rx="2.5"{edge}/>'
    else:
        # no tile: the white logo takes the gradient and grows, so it can be seen on light and dark
        rest = svg[m.end():].replace("#9fb4dc", "#__w__").replace("#ffffff", "url(#g)").replace("#__w__", "#ffffff")
        end = rest.rindex("</svg>")
        return (svg[:m.start()] + '<g transform="translate(32 32) scale(1.42) translate(-32 -32)">' + rest[:end] + "</g></svg>\n")
    return svg[:m.start()] + new + svg[m.end():]


def symbol_colour(a, b):
    """The little symbols on white folders: between your two colours, darker if that would be too pale to see."""
    mid = [(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2 for i in (1, 3, 5)]
    light = (mid[0] * 299 + mid[1] * 587 + mid[2] * 114) / 1000
    return "#" + "".join(f"{int(v * min(1, 175 / max(light, 1))):02x}" for v in mid)


def coloured(svg, a, b):
    if (a.lower(), b.lower()) != DEFAULT:
        svg = svg.replace("#9fb4dc", symbol_colour(a, b))
    svg = re.sub(r'(<stop offset="0" stop-color=")#[0-9a-fA-F]{6}', r"\g<1>" + a, svg)
    return re.sub(r'(<stop offset="1" stop-color=")#[0-9a-fA-F]{6}', r"\g<1>" + b, svg)


# ----------------------------------------------------------------------------- folders
FOLDERS = [   # what it is called, the icon it uses
    ("documents", "Documents", "folder-documents"), ("downloads", "Downloads", "folder-download"),
    ("pictures", "Pictures", "folder-pictures"), ("music", "Music", "folder-music"), ("videos", "Videos", "folder-videos"),
    ("desktop", "Desktop", "user-desktop"), ("home", "Home", "user-home"), ("projects", "Projects", "folder-projects"),
    ("games", "Games", "folder-games"), ("other", "Every other folder", "folder"),
]
FOLDER_COLOURS = {   # the ones in the right-click menu
    "red": ("#e0626f", "#e88a95"), "orange": ("#e89a5f", "#efbd8a"), "yellow": ("#e6c35c", "#efd78a"), "green": ("#5fa777", "#8fc9a0"),
    "blue": ("#5f8fd8", "#8fb4e8"), "purple": ("#9a7fd8", "#c0a4ec"), "pink": ("#e08ab4", "#eab0d0"), "grey": ("#8c96a3", "#b0b8c2"),
}


def second(a):
    """A lighter partner for one colour."""
    return "#" + "".join(f"{min(255, int(int(a[i:i + 2], 16) * .78 + 56)):02x}" for i in (1, 3, 5))


OWN_FOLDERS = os.path.join(DATA, "devium", "folders")


def folder_picture(a, b):
    """A plain folder in this colour, for one single folder (its .directory file points here)."""
    try:
        svg = open(os.path.join(SYS_ICONS, "Devium", "scalable", "places", "folder.svg")).read()
    except OSError:
        return ""
    path = os.path.join(OWN_FOLDERS, f"{a[1:]}-{b[1:]}.svg")
    os.makedirs(OWN_FOLDERS, exist_ok=True)
    with open(path, "w") as f:
        f.write(shaped(coloured(svg, a, b), studio("shape", "")))
    return path


def colour_folder(folder, a=None, b=None):
    """One folder in its own colour (Dolphin shows it). No colour: back to normal."""
    path = os.path.join(folder, ".directory")
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        lines = []
    lines = [l for l in lines if not l.startswith("Icon=")]
    if a:
        if "[Desktop Entry]" not in lines:
            lines.append("[Desktop Entry]")
        lines.insert(lines.index("[Desktop Entry]") + 1, "Icon=" + folder_picture(a, b or a))
    if [l for l in lines if l.strip() and l != "[Desktop Entry]"]:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    elif os.path.exists(path):
        os.remove(path)


def redraw_own_folders():
    for f in glob.glob(os.path.join(OWN_FOLDERS, "*-*.svg")):
        m = re.fullmatch(r"([0-9a-f]{6})-([0-9a-f]{6})\.svg", os.path.basename(f))
        if m:
            folder_picture("#" + m[1], "#" + m[2])


def user_theme(name):
    return os.path.join(DATA, "icons", name)


def write_index(name, with_web=False):
    """Our own index.theme (a copy of the system one)."""
    src = os.path.join(SYS_ICONS, name, "index.theme")
    try:
        text = open(src, encoding="utf-8").read()
    except OSError:
        return
    if with_web and WEB_DIR not in text:
        text = re.sub(r"^(Directories=.*)$", r"\1," + WEB_DIR, text, count=1, flags=re.M)
        text += f"\n[{WEB_DIR}]\nSize=256\nType=Fixed\nContext=Applications\n"
    with open(os.path.join(user_theme(name), "index.theme"), "w", encoding="utf-8") as f:
        f.write(text)


def reset_managed(name):
    """Forget what we made before (only in a folder with our mark), so old colours and old website icons go away."""
    base = user_theme(name)
    if os.path.isfile(os.path.join(base, MARK)):
        shutil.rmtree(base, ignore_errors=True)
    elif os.path.isdir(base):
        return False        # a folder that is not ours: leave it alone
    return True


# ----------------------------------------------------------------------------- accent colour
def recolour_themes():
    """Copy each Devium icon theme into your folder with the accent colours in the gradient (undo: the Devium blue)."""
    a, b = icon_colours()
    shape = studio("shape", "")
    folders = {icon: studio("folders", {}).get(key) for key, _name, icon in FOLDERS}
    places = os.path.join(SYS_ICONS, "Devium", "scalable", "places")      # some names are links to another folder's icon
    folders = {os.path.basename(os.path.realpath(os.path.join(places, k + ".svg")))[:-4]: v for k, v in folders.items() if v}
    redraw_own_folders()
    for name in THEMES:
        if not reset_managed(name):
            continue
        src = os.path.join(SYS_ICONS, name)
        if not os.path.isdir(src) or (a, b) == DEFAULT and not shape and not folders:
            continue
        dst = user_theme(name)
        os.makedirs(dst, exist_ok=True)
        for sub in ("scalable",):
            if os.path.isdir(os.path.join(src, sub)):
                shutil.copytree(os.path.join(src, sub), os.path.join(dst, sub), symlinks=True, dirs_exist_ok=True)
        for path in glob.glob(os.path.join(dst, "scalable", "*", "*.svg")):
            if os.path.islink(path):
                continue
            try:
                text = open(path, encoding="utf-8").read()
            except OSError:
                continue
            own = folders.get(os.path.basename(path)[:-4]) if os.path.basename(os.path.dirname(path)) == "places" else None
            new = shaped(coloured(text, *(own or (a, b))), shape)
            if new != text:
                open(path, "w", encoding="utf-8").write(new)
        open(os.path.join(dst, MARK), "w").close()
        write_index(name, False)


# ----------------------------------------------------------------------------- websites installed as apps
def web_apps():
    """[(icon name, site address or "")] for the 'Install as app' shortcuts of Chromium-based browsers."""
    apps = []
    for f in glob.glob(os.path.join(DATA, "applications", "*.desktop")):
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        entry = text.split("\n[", 1)[0]
        exec_line = re.search(r"^Exec=(.*)$", entry, re.M)
        icon = re.search(r"^Icon=(.*)$", entry, re.M)
        if not exec_line or not icon:
            continue
        cmd = exec_line.group(1)
        if "--app-id=" not in cmd and not re.search(r"--app=https?://", cmd):
            continue
        name = icon.group(1).strip()
        if not name or name.startswith("/"):
            continue
        url = re.search(r"--app=(https?://\S+)", cmd)
        apps.append((name, url.group(1) if url else ""))
    return apps


WEB_MODE_FILE = os.path.join(CONFIG, "devium", "webapp-icons")
ORIG_DIR = os.path.join(DATA, "devium", "webapp-icons", "orig")
STATE_FILE = os.path.join(DATA, "devium", "webapp-icons", "state.json")
HICOLOR = os.path.join(DATA, "icons", "hicolor")


def web_mode():
    """tile (the favicon on the Devium tile, the default), favicon (just the favicon), or off (leave the browser's icon)."""
    try:
        m = open(WEB_MODE_FILE).read().strip().lower()
    except OSError:
        return "tile"
    return m if m in ("tile", "favicon", "off") else "tile"


def set_web_mode(mode):
    os.makedirs(os.path.dirname(WEB_MODE_FILE), exist_ok=True)
    with open(WEB_MODE_FILE, "w") as f:
        f.write(mode + "\n")


def sha(path):
    try:
        return hashlib.sha1(open(path, "rb").read()).hexdigest()
    except OSError:
        return ""


def browser_icons(name):
    """{size: path} of the icon the browser saved for this app, in your own icon folder (where the menu finds it)."""
    found = {}
    for p in glob.glob(os.path.join(HICOLOR, "*", "apps", name + ".png")):
        m = re.search(r"/(\d+)x\d+/apps/", p)
        if m:
            found[int(m.group(1))] = p
    return found


def fetch_favicon(url):
    """Last resort: the site's own /favicon.ico (one small request to the site you installed)."""
    host = urlparse(url)
    if not host.netloc:
        return None
    try:
        req = urllib.request.Request(f"{host.scheme}://{host.netloc}/favicon.ico", headers={"User-Agent": "Devium icons"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = r.read(2_000_000)
    except Exception:
        return None
    cache = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.join(HOME, ".cache")), "devium", "favicons")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, hashlib.sha1(host.netloc.encode()).hexdigest() + ".ico")
    with open(path, "wb") as f:
        f.write(data)
    return path


def open_favicon(path):
    """The biggest picture in a favicon file (an .ico holds several), with the empty border cut off, as RGBA."""
    from PIL import Image
    if path.lower().endswith((".svg", ".svgz")):
        import auto_icons
        fav = auto_icons.load(path)
    else:
        fav = Image.open(path)
    try:
        if getattr(fav, "ico", None):
            fav = fav.ico.getimage(max(fav.ico.sizes()))
    except Exception:
        pass
    fav = fav.convert("RGBA")
    box = fav.getbbox()
    return fav.crop(box) if box else fav


def empty_tile(a, b):
    """The Devium tile (gradient, in the shape you picked) with nothing on it, 256 x 256. None if you picked "no tile"."""
    from PIL import Image, ImageDraw
    S = 256
    shape = studio("shape", "")
    if shape == "none":
        return None
    ca = tuple(int(a[i:i + 2], 16) for i in (1, 3, 5))
    cb = tuple(int(b[i:i + 2], 16) for i in (1, 3, 5))
    grad = Image.new("RGBA", (S, S))
    grad.putdata([tuple(int(ca[i] * (1 - t) + cb[i] * t) for i in range(3)) + (255,)
                  for y in range(S) for x in range(S) for t in ((x + y) / (2 * (S - 1)),)])
    mask = Image.new("L", (S, S), 0)
    corner = {"circle": 112, "squircle": 84, "square": 12}.get(shape, 56)
    ImageDraw.Draw(mask).rounded_rectangle((16, 16, 240, 240), corner, fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle((18, 18, 238, 238), max(corner - 2, 2), outline=(255, 255, 255, 64), width=2)
    return out


def centred(img, size):
    """A picture in the middle of an empty 256 x 256 square."""
    from PIL import Image
    k = size / max(img.size)
    img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    out.alpha_composite(img, ((256 - img.width) // 2, (256 - img.height) // 2))
    return out


def tile(favicon_path, a, b):
    """The Devium tile (accent gradient, rounded square) with the favicon in the middle, 256 x 256."""
    from PIL import Image, ImageFilter
    S = 256
    out = empty_tile(a, b)
    if out is None:
        return plain(favicon_path)
    fav = open_favicon(favicon_path)
    k = 124 / max(fav.size)
    fav = fav.resize((max(1, int(fav.width * k)), max(1, int(fav.height * k))), Image.LANCZOS)
    pos = ((S - fav.width) // 2, (S - fav.height) // 2)
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow.paste((20, 24, 32, 90), (pos[0], pos[1] + 4), fav.getchannel("A"))
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    out.alpha_composite(fav, pos)
    return out


def plain(favicon_path):
    """Just the favicon, centred in a transparent square (256 x 256)."""
    return centred(open_favicon(favicon_path), 232)


def web_icons(verbose=False):
    """Websites installed as apps: put the favicon on the Devium tile (or just the favicon) in the icon the browser made,
    so the menu, dock and Spotlight all show it. The browser's own picture is kept and put back by "off"."""
    say = print if verbose else (lambda *_a: None)
    # beta19.5 put these in a Devium theme folder, which not every desktop reads: remove that, use the browser's icons
    for theme in THEMES:
        base = user_theme(theme)
        if os.path.isfile(os.path.join(base, MARK)):
            shutil.rmtree(os.path.join(base, "256x256"), ignore_errors=True)
            if os.path.isdir(os.path.join(base, "scalable")):
                write_index(theme, False)
            else:
                shutil.rmtree(base, ignore_errors=True)
    mode = web_mode()
    try:
        import PIL  # noqa: F401
    except ImportError:
        say("The Pillow picture library is missing, so no icons were made.")
        return
    try:
        state = json.load(open(STATE_FILE))
    except (OSError, ValueError):
        state = {}
    a, b = icon_colours()
    apps = web_apps()
    say(f"Mode: {mode}. Websites installed as apps found: {len(apps)}")
    names = set()
    for name, url in apps:
        names.add(name)
        mine = state.setdefault(name, {})
        icons = browser_icons(name)
        os.makedirs(ORIG_DIR, exist_ok=True)
        # what is in the icon folder: ours (we know its checksum) or the browser's (keep a copy as the original)
        for size, path in icons.items():
            if mine.get(str(size)) != sha(path):
                shutil.copy2(path, os.path.join(ORIG_DIR, f"{name}-{size}.png"))
                mine.pop(str(size), None)
        origs = {}
        for f in glob.glob(os.path.join(ORIG_DIR, f"{name}-*.png")):
            m = re.search(r"-(\d+)\.png$", f)
            if m:
                origs[int(m.group(1))] = f
        targets = sorted(origs) if origs else []
        if not origs and url and mode != "off":
            fav = fetch_favicon(url)
            if fav:
                targets = [256]
                origs = {256: fav}
        say(f"  {name}: browser icon sizes {sorted(icons) or 'none'}, using {sorted(origs) or 'nothing'}")
        if not origs:
            say("    no picture found for this app (no icon saved by the browser, no address to fetch a favicon from)")
            continue
        source = origs[max(origs)]
        for size in targets:
            dest = os.path.join(HICOLOR, f"{size}x{size}", "apps", name + ".png")
            if mode == "off":
                if os.path.isfile(origs.get(size, "")) and mine.get(str(size)) == sha(dest):
                    shutil.copy2(origs[size], dest)
                mine.pop(str(size), None)
                continue
            try:
                img = tile(source, a, b) if mode == "tile" else plain(source)
                if size != 256:
                    from PIL import Image
                    img = img.resize((size, size), Image.LANCZOS)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                img.save(dest)
                mine[str(size)] = sha(dest)
                say(f"    wrote {dest}")
            except Exception as e:
                say(f"    could not make the {size} px icon: {e}")
    # apps that are gone: take our icons away (the browser removes its own)
    for name in [n for n in state if n not in names]:
        for size, h in state[name].items():
            dest = os.path.join(HICOLOR, f"{size}x{size}", "apps", name + ".png")
            if sha(dest) == h:
                try:
                    os.remove(dest)
                except OSError:
                    pass
        state.pop(name)
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


# ----------------------------------------------------------------------------- icons you picked for an app yourself
APP_ICONS = os.path.join(CONFIG, "devium", "app-icons.json")      # {"firefox.desktop": {"picture" or "emoji", "tile"}}
APP_ART = os.path.join(DATA, "devium", "app-icons")
USER_APPS = os.path.join(DATA, "applications")
OLD_ICON = "X-Devium-Icon"          # the icon the app had
COPIED = "X-Devium-Copied"          # the file is our copy of the system's: delete it to undo


def app_dirs():
    dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    extra = [os.path.join(DATA, "flatpak/exports/share"), "/var/lib/flatpak/exports/share"]
    return [os.path.join(d, "applications") for d in extra + dirs if d]


def app_file(app):
    """The app's own launcher file, not the copy we made."""
    mine = os.path.join(USER_APPS, app)
    if os.path.isfile(mine) and f"\n{COPIED}=" not in read_text(mine):
        return mine
    return next((p for d in app_dirs() if os.path.isfile(p := os.path.join(d, app))), None)


def read_text(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def app_choices():
    try:
        v = json.load(open(APP_ICONS))
        return {k: c for k, c in v.items() if re.fullmatch(r"[\w.+@ -]+\.desktop", k) and isinstance(c, dict)}
    except (OSError, ValueError, AttributeError):
        return {}


def emoji_picture(text, path):
    """An emoji as a 256 x 256 picture."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QFont, QGuiApplication, QImage, QPainter
    if not QGuiApplication.instance():
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        emoji_picture.app = QGuiApplication(["devium-icons"])
    img = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    f = QFont("Noto Color Emoji")
    f.setPixelSize(190)
    p.setFont(f)
    p.drawText(QRectF(0, 0, 256, 256), Qt.AlignmentFlag.AlignCenter, text)
    p.end()
    img.save(path)


def app_picture(app, c):
    """Draw the icon for one app and return the file, or None if its picture can't be used."""
    os.makedirs(APP_ART, exist_ok=True)
    source = c.get("picture", "")
    if c.get("emoji"):
        source = os.path.join(APP_ART, hashlib.sha1(c["emoji"].encode()).hexdigest()[:12] + "-emoji.png")
        emoji_picture(c["emoji"], source)
    if not os.path.isfile(source):
        return None
    try:
        img = tile(source, *icon_colours()) if c.get("tile") else plain(source)
    except Exception:
        return None
    # the name changes with the picture, so the desktop never shows an old copy
    path = os.path.join(APP_ART, f"{app[:-8]}-{hashlib.sha1(img.tobytes()).hexdigest()[:8]}.png")
    if not os.path.exists(path):
        img.save(path)
    return path


def original(text):
    """A launcher of your own as it was before we put an icon in it."""
    m = re.search(rf"^{OLD_ICON}=(.*)\n?", text, re.M)
    if not m:
        return text
    text = text.replace(m[0], "", 1)
    return re.sub(r"^Icon=.*$" if m[1] else r"^Icon=.*\n", lambda _m: "Icon=" + m[1] if m[1] else "", text, count=1, flags=re.M)


def undo_app(app):
    """Put one app's own icon back."""
    mine = os.path.join(USER_APPS, app)
    text = read_text(mine)
    if f"\n{COPIED}=" in text:
        os.remove(mine)
    elif f"\n{OLD_ICON}=" in text:
        with open(mine, "w", encoding="utf-8") as f:
            f.write(original(text))


def launcher(source, picture):
    """An app's launcher with this picture as its icon, and a note of what it had."""
    text = original(read_text(source))
    icon = re.search(r"^Icon=(.*)$", text, re.M)
    extra = f"{OLD_ICON}={icon[1] if icon else ''}\n"
    if source != os.path.join(USER_APPS, os.path.basename(source)):
        extra += f"{COPIED}=1\n"
    if icon:
        text = re.sub(r"^Icon=.*$", lambda _m: "Icon=" + picture, text, count=1, flags=re.M)
    else:
        extra += f"Icon={picture}\n"
    return text.replace("[Desktop Entry]\n", "[Desktop Entry]\n" + extra, 1)


def app_icons():
    """Give apps their icon: the ones you picked yourself, and the ones new apps get by themselves (auto_icons.py).
    Launchers are compared with the system's every time, so app updates still count. Only what changed is written:
    this also runs when a launcher changes, and must not wake itself. True if something changed."""
    import auto_icons
    import fcntl
    os.makedirs(APP_ART, exist_ok=True)
    lock = open(os.path.join(APP_ART, ".lock"), "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    import this_desktop
    # GNOME and friends: apps show their own icons there. Your picks are kept, and come back in KDE and Xfce.
    choices, auto = ({}, {}) if this_desktop.off() else (app_choices(), auto_icons.update())
    before = {p: read_text(p) for p in glob.glob(os.path.join(USER_APPS, "*.desktop")) if f"\n{OLD_ICON}=" in read_text(p)}
    want = {}
    for app in {**auto, **choices}:
        source = app_file(app)
        if not source:
            continue
        picture = app_picture(app, choices[app]) if app in choices else auto_icons.picture(app, auto[app])
        if not picture:
            continue
        mine = os.path.join(USER_APPS, app)
        want[mine] = (launcher(source, picture), 0o755 if os.access(source, os.X_OK) else 0o644)
    changed = False
    for path in before:
        if path not in want:
            undo_app(os.path.basename(path))
            changed = True
    for path, (text, mode) in want.items():
        if text != read_text(path):
            os.makedirs(USER_APPS, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(path, mode)
            changed = True
    used = {m[1] for t, _m in want.values() if (m := re.search(r"^Icon=(.*)$", t, re.M))}
    for f in glob.glob(os.path.join(APP_ART, "*-????????.png")):       # pictures nothing uses now
        if f not in used and not os.path.basename(f).startswith("own-"):
            os.remove(f)
    if changed:
        for cmd in (["update-desktop-database", "-q", USER_APPS], ["kbuildsycoca6"]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    return changed


def tell_desktop():
    """Ask KDE (and anything that listens) to look at the icons again."""
    subprocess.run(["dbus-send", "--session", "--type=signal", "/KGlobalSettings",
                    "org.kde.KGlobalSettings.notifyChange", "int32:4", "int32:0"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("-h", "--help"):
        print(__doc__)
        return 0
    if what == "folder" and len(sys.argv) > 3:      # folder COLOUR|normal FOLDER...  (right-click a folder in Dolphin)
        a = sys.argv[2]
        if a not in ("normal", *FOLDER_COLOURS) and not re.fullmatch(r"#[0-9a-fA-F]{6}", a):
            print("Use a colour like #e0626f, or normal.")
            return 1
        pair = (None, None) if a == "normal" else FOLDER_COLOURS.get(a) or (a, second(a))
        for folder in sys.argv[3:]:
            if os.path.isdir(folder):
                try:
                    colour_folder(folder, *pair)
                except OSError:
                    print("You can't change that folder.")
                    return 1
        return 0
    if what in ("all", "accent"):
        recolour_themes()
    if what in ("all", "webapps"):
        web_icons("-v" in sys.argv or "--verbose" in sys.argv)
    changed = app_icons() if what in ("all", "apps", "newapps") else False
    if what in ("all", "accent", "webapps", "apps") or changed:
        try:
            tell_desktop()
        except (OSError, subprocess.TimeoutExpired):
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
