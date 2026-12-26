"""New apps get a Devium icon by themselves: the background of their own icon is taken away, and what is left (the logo)
goes on the Devium tile. All of it is arithmetic on this computer: no AI, no internet.

How the background is found:
  1. Cut off the empty border. Is what is left a square, a rounded square or a circle? If not, it is a drawing without a
     background, and it is used as it is.
  2. If it is: read the colours just inside its edge and fit a smooth colour slope through them,
     so plain and gradient backgrounds both work. If the edge has no such slope, nothing is taken away.
  3. Every point is compared with the slope. Close to it: background. Far from it: logo. In between: a soft edge, with the
     background's share of the colour taken out again.
  4. A logo in one colour becomes white, like the Devium icons. Other logos keep their colours.
  5. If too little, too much or only a blur is left, the whole icon is used: a square one fills the tile, others sit on it.
"""
import glob
import hashlib
import json
import os
import re

import devium_icons as D

VERSION = "1"            # change this when the drawing changes: every picture is made again
SETTINGS = os.path.join(D.CONFIG, "devium", "auto-icons.json")
SIZE = 176               # the size the sums are done at (the logo is about this big on the 256 tile)


# ---------------------------------------------------------------- settings
def settings():
    """on: new apps get an icon by themselves. apps: the ones that have. skip: leave these alone. seen: apps that were
    there before (None until the first look)."""
    try:
        v = json.load(open(SETTINGS))
    except (OSError, ValueError):
        v = {}
    v = v if isinstance(v, dict) else {}
    names = lambda key: [a for a in v.get(key) or [] if isinstance(a, str) and re.fullmatch(r"[\w.+@ -]+\.desktop", a)]
    return {"on": v.get("on") is not False, "apps": names("apps"), "skip": names("skip"),
            "seen": names("seen") if isinstance(v.get("seen"), list) else None}


def save(v):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    tmp = f"{SETTINGS}.{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump({**v, "apps": sorted(set(v["apps"])), "skip": sorted(set(v["skip"])),
                   "seen": None if v["seen"] is None else sorted(set(v["seen"]))}, f, indent=1)
    os.replace(tmp, SETTINGS)


# ---------------------------------------------------------------- which apps, which picture
def entry(path):
    return D.read_text(path).split("\n[Desktop Action", 1)[0]


def value(text, key):
    m = re.search(rf"^{key}\s*=\s*(.*)$", text, re.M)
    return m[1].strip() if m else ""


def every_app():
    """{app.desktop: icon name} for everything in the menu. Our own copies are read past."""
    out = {}
    for d in [D.USER_APPS] + D.app_dirs():
        for path in glob.glob(os.path.join(d, "*.desktop")):
            app = os.path.basename(path)
            if app in out or not re.fullmatch(r"[\w.+@ -]+\.desktop", app):
                continue
            text = entry(path)
            if f"\n{D.COPIED}=" in text:
                continue
            out[app] = None
            if value(text, "Type") != "Application" or re.search(r"^(NoDisplay|Hidden)\s*=\s*true", text, re.M | re.I):
                continue
            if "--app-id=" in text or re.search(r"--app=https?://", text):      # websites have their own way (web_icons)
                continue
            out[app] = value(text, D.OLD_ICON) or value(text, "Icon")
    return {a: i for a, i in out.items() if i}


def has_devium_icon(name):
    base = os.path.join(D.SYS_ICONS, "Devium", "scalable")
    return not name.startswith("/") and bool(glob.glob(os.path.join(base, "*", glob.escape(name) + ".svg")))


def give(app):
    """This app gets a Devium icon, also if it was there before."""
    v = settings()
    save({**v, "apps": v["apps"] + [app], "skip": [a for a in v["skip"] if a != app]})


def leave(app):
    """This app keeps its own icon, whatever happens."""
    v = settings()
    save({**v, "skip": v["skip"] + [app]})


def switch(on):
    save({**settings(), "on": on})


def picture_of(name):
    """The best file for an icon name: a drawing (svg), else the biggest picture."""
    if name.startswith("/"):
        return name if os.path.isfile(name) else None
    name = re.sub(r"\.(png|svg|xpm)$", "", name)
    if not re.fullmatch(r"[\w.+@ -]+", name):
        return None
    bases = [os.path.join(D.DATA, "icons")] + [os.path.join(os.path.dirname(d), "icons") for d in D.app_dirs()]
    best = (0, None)
    for base in dict.fromkeys(bases):
        for theme in ("hicolor", "breeze", "Adwaita", "gnome"):
            for f in glob.glob(os.path.join(base, theme, "*", "apps", name + ".*")) + \
                    glob.glob(os.path.join(base, theme, "apps", "*", name + ".*")):
                m = re.search(r"/(\d+)(?:x\d+)?(@2x?)?/", f[len(base):])
                size = 1000 if f.endswith(".svg") else int(m[1]) * (2 if m[2] else 1) if m and f.endswith(".png") else 0
                if size > best[0] and "symbolic" not in f:
                    best = (size, f)
        if best[1]:
            return best[1]
    for d in dict.fromkeys(os.path.join(os.path.dirname(d), "pixmaps") for d in D.app_dirs()):
        for ext in (".svg", ".png", ".xpm"):
            if os.path.isfile(f := os.path.join(d, name + ext)):
                return f
    return None


# ---------------------------------------------------------------- the picture itself
def load(path, size=256):
    """A picture file as RGBA. Drawings (svg) are drawn big enough first."""
    from PIL import Image
    if not path.lower().endswith((".svg", ".svgz")):
        img = Image.open(path)
        if img.width * img.height > 4096 * 4096:
            raise ValueError("too big")
        return img.convert("RGBA")
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QGuiApplication, QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer
    if not QGuiApplication.instance():
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        load.app = QGuiApplication(["devium-icons"])
    r = QSvgRenderer(path)
    box = r.viewBoxF()
    if not r.isValid() or box.width() <= 0 or box.height() <= 0:
        raise ValueError("not a drawing")
    k = size / max(box.width(), box.height())
    img = QImage(round(box.width() * k), round(box.height() * k), QImage.Format.Format_RGBA8888)
    img.fill(0)
    p = QPainter(img)
    r.render(p, QRectF(0, 0, img.width(), img.height()))
    p.end()
    bits = img.constBits()
    bits.setsize(img.sizeInBytes())
    return Image.frombuffer("RGBA", (img.width(), img.height()), bytes(bits), "raw", "RGBA", img.bytesPerLine(), 1)


def trimmed(img, least=100):
    box = img.getchannel("A").point(lambda a: 255 if a > least else 0).getbbox()
    return img.crop(box) if box else img


def plane(points):
    """The smooth slope c = p + q*x + r*y through [(x, y, value)] (least squares)."""
    n = len(points)
    mx, my, mv = (sum(p[i] for p in points) / n for i in range(3))
    xx = sum((p[0] - mx) ** 2 for p in points)
    yy = sum((p[1] - my) ** 2 for p in points)
    xy = sum((p[0] - mx) * (p[1] - my) for p in points)
    xv = sum((p[0] - mx) * (p[2] - mv) for p in points)
    yv = sum((p[1] - my) * (p[2] - mv) for p in points)
    det = xx * yy - xy * xy
    q, r = ((xv * yy - yv * xy) / det, (yv * xx - xv * xy) / det) if det > 1e-6 else (0, 0)
    return mv - q * mx - r * my, q, r


def outline(solid):
    """How square a filled shape is: 2 is a circle, 4 a squircle, more a (rounded) square. None: it is not such a shape."""
    small = solid.resize((64, 64)).load()
    best = (0, None)
    for n in (2, 2.5, 3, 4, 5, 6, 8, 12, 20, 60):
        both = either = 0
        for y in range(64):
            for x in range(64):
                here = small[x, y] > 127
                there = abs((x - 31.5) / 32) ** n + abs((y - 31.5) / 32) ** n <= 1
                both += here and there
                either += here or there
        best = max(best, (both / max(either, 1), n))
    return best[1] if best[0] > 0.955 else None


def cut_out(img):
    """(kind, picture): "logo" is only the logo (its background is gone, or it never had one), "square" and "round" are
    whole icons whose background can't be taken away."""
    from PIL import Image, ImageFilter
    img = trimmed(img)
    k = SIZE / max(img.size)
    img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    w, h = img.size
    alpha = img.getchannel("A")
    solid = alpha.point(lambda a: 255 if a > 200 else 0)
    form = outline(solid) if min(w, h) > 0.9 * max(w, h) else None
    if not form:
        return "logo", img
    whole = "square" if form >= 4 else "round"
    # just inside the edge, all the way round (the outermost line is often a highlight or a shadow)
    pad = Image.new("L", (w + 40, h + 40), 0)
    pad.paste(solid, (20, 20))
    inner = lambda n: pad.filter(ImageFilter.MinFilter(n)).crop((20, 20, 20 + w, 20 + h)).load()
    a, b, px, al = inner(9), inner(19), img.load(), alpha.load()
    ring = [(x, y) for y in range(h) for x in range(w) if a[x, y] and not b[x, y]]
    if len(ring) < 200:
        return whole, img
    # fit, leave out what doesn't belong (a logo that touches the edge), fit again
    use = ring
    for _ in range(4):
        slope = [plane([(x, y, px[x, y][c]) for x, y in use]) for c in range(3)]
        off = lambda x, y: max(abs(px[x, y][c] - (s[0] + s[1] * x + s[2] * y)) for c, s in enumerate(slope))
        dist = sorted((off(x, y), x, y) for x, y in ring)
        limit = max(dist[int(len(dist) * 0.6)][0] * 1.8, 10)
        use = [(x, y) for d, x, y in dist if d <= limit]
    near = [d for d, _x, _y in dist if d <= 26]
    if len(near) < 0.72 * len(ring):
        return whole, img
    low = max(14.0, near[int(len(near) * 0.95)] * 1.25)
    high = low + 38
    out = Image.new("RGBA", (w, h))
    po, kept, total, soft = out.load(), 0, 0, 0
    c9 = inner(5)
    far = Image.new("L", (w, h))
    fa = far.load()
    for y in range(h):
        for x in range(w):
            fa[x, y] = min(255, round(off(x, y)))
    logo = far.filter(ImageFilter.MaxFilter(5)).load()                                       # how far the logo itself is, next to this point
    edge = far.point(lambda v: 255 if v <= low else 0).filter(ImageFilter.MaxFilter(3)).load()      # does it touch the background?
    for y in range(h):
        for x in range(w):
            if not c9[x, y]:      # the very edge: highlights and outlines belong to the background
                continue
            total += 1
            back = [min(255, max(0, s[0] + s[1] * x + s[2] * y)) for s in slope]
            here = px[x, y]
            d = max(abs(here[c] - back[c]) for c in range(3))
            if d <= low:
                continue
            t = min(1.0, (d - low) / (high - low))
            kept += t
            soft += t < 0.85
            if edge[x, y]:      # half logo, half background: take the background's half out
                t = min(t, max(0.05, d / logo[x, y]))
            po[x, y] = tuple(round(min(255, max(0, (here[c] - (1 - t) * back[c]) / t))) for c in range(3)) + (round(t * al[x, y]),)
    if not total or not 0.03 < kept / total < 0.72 or soft > 0.45 * kept:
        return whole, img
    # specks: a shadow or a bit of texture is not a logo
    clean = out.getchannel("A").filter(ImageFilter.MedianFilter(3))
    out.putalpha(clean)
    return "logo", trimmed(out, 60)


def one_colour(img):
    """Is this logo drawn in one colour? (then it can be white, like Devium's own)"""
    import colorsys
    small = img.resize((48, max(1, round(48 * img.height / img.width))))
    points = [p for p in small.getdata() if p[3] > 200]
    if len(points) < 20:
        return False
    light = sorted((p[0] * 299 + p[1] * 587 + p[2] * 114) / 1000 for p in points)
    if light[int(len(light) * 0.95)] - light[int(len(light) * 0.05)] > 46:
        return False
    hues = [colorsys.rgb_to_hsv(*(v / 255 for v in p[:3])) for p in points]
    strong = [t[0] for t in hues if t[1] > 0.25 and t[2] > 0.2]
    if len(strong) < 0.15 * len(points):
        return True
    if len(strong) < 0.85 * len(points):
        return False
    turn = lambda x, y: min(abs(x - y), 1 - abs(x - y))
    middle = sorted(strong)[len(strong) // 2]
    return sum(turn(t, middle) < 0.07 for t in strong) > 0.9 * len(strong)


def draw(path, a, b):
    """The app's icon on the Devium tile, 256 x 256."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    kind, art = cut_out(load(path))
    shape = D.studio("shape", "")
    base = D.empty_tile(a, b)
    if base is None:         # "none": no tile, just the logo
        return D.centred(art if kind == "logo" else trimmed(load(path)), 232)
    if kind == "square":     # it is a tile already: it fills ours
        art = trimmed(load(path)).resize((224, 224), Image.LANCZOS)
        layer = Image.new("RGBA", (256, 256))
        layer.paste(art, (16, 16))
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), base.getchannel("A")))
        base.alpha_composite(layer)
        return base
    if kind == "logo" and one_colour(art):
        art = Image.merge("RGBA", (*(Image.new("L", art.size, 255) for _ in range(3)), art.getchannel("A")))
    # logos that fill their box look bigger than thin ones: give both about the same weight
    fill = sum(art.getchannel("A").resize((32, 32)).getdata()) / (255 * 1024)
    want = 172 if fill < 0.45 else 164 if fill < 0.7 else 154
    if shape == "circle":
        want = round(want * 0.9)
    k = want / max(art.size)
    art = art.resize((max(1, round(art.width * k)), max(1, round(art.height * k))), Image.LANCZOS)
    pos = ((256 - art.width) // 2, (256 - art.height) // 2)
    shadow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    shadow.paste((20, 24, 32, 80), (pos[0], pos[1] + 4), art.getchannel("A"))
    base.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    base.alpha_composite(art, pos)
    return base


def picture(app, icon):
    """The finished icon for one app: made once, and again when its own icon, your colours or your shape change."""
    source = picture_of(icon)
    if not source:
        return None
    a, b = D.icon_colours()
    try:
        key = hashlib.sha1("|".join((VERSION, D.sha(source), a, b, D.studio("shape", ""))).encode()).hexdigest()[:8]
        path = os.path.join(D.APP_ART, f"{app[:-8]}-{key}.png")
        if not os.path.exists(path):
            os.makedirs(D.APP_ART, exist_ok=True)
            img = draw(source, a, b)
            img.save(path + ".tmp", "PNG")
            os.replace(path + ".tmp", path)
        return path
    except Exception:      # a broken picture: that app just keeps its own icon
        return None


# ---------------------------------------------------------------- which apps have one now
def update(everything=False):
    """Look for new apps. Returns {app: its own icon name} for every app that should have a Devium icon."""
    v = settings()
    if os.path.exists(os.path.join(D.CONFIG, "devium", "base-desktop")):      # Devium's looks are taken off
        return {}
    apps = every_app()
    before = settings()
    if everything:
        v["apps"] = list(apps)
    elif v["on"] and v["seen"] is not None:      # (the first look: what is there already stays as it is)
        v["apps"] += [a for a in apps if a not in v["seen"]]
    v["seen"] = sorted(apps)     # an app that is removed and comes back counts as new
    v["apps"] = sorted({a for a in v["apps"] if a in apps})
    if v != before:
        save(v)
    if not v["on"]:
        return {}
    return {a: apps[a] for a in v["apps"] if a not in v["skip"] and not has_devium_icon(apps[a])}
