"""Window buttons and corners you make yourself (Devium Tools > Make it yours > Window buttons and corners).

KDE Plasma: a small window theme in your own folder, used by KWin's own theme engine (Aurorae). Xfce: a small xfwm4 theme.
Hyprland has no title bars, so only the corners. If anything a theme needs is missing, the normal title bars stay: a window
without a close button is worse than one that looks plain.
"""
import glob
import hashlib
import json
import os
import re
import shutil

import look_studio as L

SHAPES = {"circle": "Circles", "rounded": "Rounded squares", "dash": "Dashes", "diamond": "Diamonds", "plain": "Just the symbols"}
COLOURS = {"traffic": "Red, yellow, green", "accent": "Your accent colour", "pastel": "Pastel", "grey": "Grey"}
SYMBOLS = {"always": "Always", "hover": "When you point at them", "never": "Never"}
ORDERS = {"XIA": "Close, minimise, maximise", "IAX": "Minimise, maximise, close", "XAI": "Close, maximise, minimise",
          "AIX": "Maximise, minimise, close", "IX": "Minimise, close", "X": "Only close"}
SIDES = {"left": "Left", "right": "Right"}
START = {"shape": "circle", "colours": "traffic", "symbols": "hover", "side": "left", "order": "XIA", "size": 14, "radius": 12}
MEMO = os.path.join(L.CONFIG, "window-before.json")
DECO = "org.kde.kdecoration2"
KEYS = ("library", "theme", "ButtonsOnLeft", "ButtonsOnRight", "BorderSize", "BorderSizeAuto")
PAD = 18      # room around the window for its shadow


def clean(v):
    if not isinstance(v, dict):
        return None
    out = {k: L.choice(v.get(k), options) or START[k] for k, options in
           (("shape", SHAPES), ("colours", COLOURS), ("symbols", SYMBOLS), ("order", ORDERS), ("side", SIDES))}
    if out["shape"] == "plain":      # nothing at all to click on would be no help
        out["symbols"] = "always"
    size, radius = L.number(v.get("size"), 10, 24), L.number(v.get("radius"), 0, 24)
    out["size"] = START["size"] if size is None else size
    out["radius"] = START["radius"] if radius is None else radius
    return out


# ----------------------------------------------------------------- drawing
def mix(a, b, t):
    ca, cb = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#%02x%02x%02x" % tuple(round(x * (1 - t) + y * t) for x, y in zip(ca, cb))


def light(c):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140


def bar_colours():
    """The title bar: {active, inactive, text, soft}, from the colour scheme in use."""
    if L.KDE:
        try:
            wm = re.search(r"^\[WM\]\n(.*?)(?=^\[|\Z)", open(os.path.join(L.CFG, "kdeglobals")).read(), re.M | re.S)
        except OSError:
            wm = None
        text = wm[1] if wm else ""
        if "activeBackground" not in text:
            try:
                scheme = open(f"/usr/share/color-schemes/{L.mode()['scheme']}.colors").read()
                text = re.search(r"^\[WM\]\n(.*?)(?=^\[|\Z)", scheme, re.M | re.S)[1]
            except (OSError, TypeError, KeyError):
                text = ""
        got = {k: "#%02x%02x%02x" % tuple(min(int(x), 255) for x in v.split(",")[:3])
               for k, v in re.findall(r"^(\w+)=(\d+,\d+,\d+)", text, re.M)}
        if "activeBackground" in got:
            a = got["activeBackground"]
            ink = got.get("activeForeground", "#1b2026" if light(a) else "#eef2f7")
            return {"active": a, "inactive": got.get("inactiveBackground", a), "text": ink, "soft": got.get("inactiveForeground", ink)}
    if L.DESKTOP != "kde" and "dark" not in L.mode().get("scheme", "dark").lower():
        return {"active": "#e9edf2", "inactive": "#f3f5f8", "text": "#1b2026", "soft": "#7b8794"}
    return {"active": "#262c35", "inactive": "#2b323b", "text": "#dde3ea", "soft": "#8b98a8"}


def button_colour(kind, spec, bar):
    if spec["colours"] == "traffic":
        return {"X": "#ff5f57", "I": "#febc2e", "A": "#28c840"}[kind]
    if spec["colours"] == "pastel":
        return {"X": "#e89ca0", "I": "#e8cd96", "A": "#a3d4aa"}[kind]
    if spec["colours"] == "accent":
        a, b = L.accent()
        return {"X": a, "I": mix(a, b, 0.5), "A": b}[kind]
    return mix(bar["active"], bar["text"], 0.38)


def symbol(kind, c, colour, width):
    """The x, - and + in a 24 x 24 box."""
    d = {"X": f"M{12 - c} {12 - c}L{12 + c} {12 + c}M{12 + c} {12 - c}L{12 - c} {12 + c}", "I": f"M{12 - c} 12H{12 + c}",
         "A": f"M{12 - c} 12H{12 + c}M12 {12 - c}V{12 + c}", "R": f"M{12 - c} {12 + c * .5}L12 {12 - c * .5}L{12 + c} {12 + c * .5}"}[kind]
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def button(kind, state, spec, bar):
    """One button in one state, in a 24 x 24 box (dashes: 40 x 24)."""
    c = button_colour("A" if kind == "R" else kind, spec, bar)
    active = "inactive" not in state
    point, press = "hover" in state, "pressed" in state
    if not active and not point and not press:
        c = mix(bar["inactive"], bar["soft"], 0.45)
    if press:
        c = mix(c, "#000000", 0.25)
    elif point:
        c = mix(c, "#ffffff", 0.14)
    shape, ox = spec["shape"], 0
    if shape == "circle":
        body = f'<circle cx="12" cy="12" r="11" fill="{c}"/>'
    elif shape == "rounded":
        body = f'<rect x="1" y="1" width="22" height="22" rx="6" fill="{c}"/>'
    elif shape == "dash":
        ox, body = 8, f'<rect x="1" y="6" width="38" height="12" rx="6" fill="{c}"/>'
    elif shape == "diamond":
        body = f'<path d="M12 1.5L22.5 12 12 22.5 1.5 12z" fill="{c}" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>'
    else:
        body = ""
    show = spec["symbols"] == "always" or spec["symbols"] == "hover" and (point or press)
    if show:
        ink = c if shape == "plain" else mix(c, "#000000", 0.62) if light(c) else "#ffffff"
        size = {"plain": 7.5, "dash": 2.8, "diamond": 4}.get(shape, 4.6)
        body += f'<g transform="translate({ox} 0)">{symbol(kind, size, ink, 3 if shape == "plain" else 2.2)}</g>'
    return body


def aspect(spec):
    return 40 / 24 if spec["shape"] == "dash" else 1


STATES = {"active": "active", "hover": "hover", "pressed": "pressed", "inactive": "inactive",
          "hover-inactive": "hover-inactive", "pressed-inactive": "pressed-inactive"}


def button_svg(kind, spec, bar):
    """All the states of one button in one file, the way Aurorae wants it."""
    w, parts = 24 * aspect(spec), []
    for i, state in enumerate(STATES):
        parts.append(f'<g id="{state}-center" transform="translate({i * 60} 0)"><rect width="{w}" height="24" fill="none"/>'
                     f'{button(kind, state, spec, bar)}</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="360" height="24" viewBox="0 0 360 24">{"".join(parts)}</svg>\n'


def frame_pieces(prefix, x0, fill, r, line):
    """The window's frame in nine pieces: the title bar's colour, round corners at the top and a soft shadow around it."""
    top, low, m = PAD + max(r, 1), PAD + 1, 24
    shade = [(d, round(0.004 + 0.0018 * (PAD - d), 4)) for d in range(PAD, 0, -1)]
    x1, x2 = x0 + top, x0 + top + m
    y1, y2 = top, top + m
    out = []

    # corners and sides share one width: the engine draws them all as wide as the side piece
    def corner(name, cx, cy, sx, sy, size, rr):
        bx, by = cx - top if sx < 0 else cx, cy - size if sy < 0 else cy
        sweep = 1 if sx * sy > 0 else 0
        pie = lambda q, style: f'<path d="M{cx} {cy}H{cx + sx * q}A{q} {q} 0 0 {sweep} {cx} {cy + sy * q}Z" {style}/>'
        body = "".join(pie(rr + d, f'fill="#000" fill-opacity="{a}"') for d, a in shade) + pie(rr, f'fill="{fill}"')
        if sy < 0 and rr > 1:      # a thin light edge along the top
            q = rr - 1
            body += (f'<path d="M{cx + sx * rr} {cy}A{rr} {rr} 0 0 {sweep} {cx} {cy + sy * rr}V{cy + sy * q}A{q} {q} 0 0 {1 - sweep} '
                     f'{cx + sx * q} {cy}Z" fill="{line}" fill-opacity="0.16"/>')
        out.append(f'<g id="{prefix}-{name}"><rect x="{bx}" y="{by}" width="{top}" height="{size}" fill="none"/>{body}</g>')

    def low_corner(name, cx, cy, sx, k):
        ex = cx + sx * k      # the window's edge: outside it only the shadow
        pie = lambda q, a: (f'<path d="M{cx} {cy}H{ex + sx * q}V{cy + 1}A{q} {q} 0 0 {1 if sx > 0 else 0} {ex} {cy + 1 + q}H{cx}Z" '
                            f'fill="#000" fill-opacity="{a}"/>')
        body = "".join(pie(d, a) for d, a in shade) + f'<rect x="{min(cx, ex)}" y="{cy}" width="{k}" height="1" fill="{fill}"/>'
        out.append(f'<g id="{prefix}-{name}"><rect x="{cx - top if sx < 0 else cx}" y="{cy}" width="{top}" height="{low}" fill="none"/>{body}</g>')

    def side(name, x, y, w, h, sx, sy, rr):
        body = ""
        for d, a in shade + [(0, 1)]:
            t = rr + d
            box = (x, y + h - t if sy < 0 else y, w, t) if sy else (x + w - t if sx < 0 else x, y, t, h)
            style = f'fill="{fill}"' if d == 0 else f'fill="#000" fill-opacity="{a}"'
            body += '<rect x="%g" y="%g" width="%g" height="%g" ' % box + style + "/>"
        if sy < 0:
            body += f'<rect x="{x}" y="{y + h - rr}" width="{w}" height="1" fill="{line}" fill-opacity="0.16"/>'
        out.append(f'<g id="{prefix}-{name}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none"/>{body}</g>')

    rr = max(r, 1)
    corner("topleft", x1, y1, -1, -1, top, rr)
    corner("topright", x2, y1, 1, -1, top, rr)
    low_corner("bottomleft", x1, y2, -1, rr)
    low_corner("bottomright", x2, y2, 1, rr)
    side("top", x1, 0, m, top, 0, -1, rr)
    side("bottom", x1, y2, m, low, 0, 1, 1)
    side("left", x1 - top, y1, top, m, -1, 0, rr)
    side("right", x2, y1, top, m, 1, 0, rr)
    out.append(f'<rect id="{prefix}-center" x="{x1}" y="{y1}" width="{m}" height="{m}" fill="{fill}"/>')
    return "".join(out)


def frame_svg(spec, bar):
    line = "#ffffff"
    body = frame_pieces("decoration", 0, bar["active"], spec["radius"], line)
    body += frame_pieces("decoration-inactive", 200, bar["inactive"], spec["radius"], line)
    for i, (name, c) in enumerate((("decoration-maximized", "active"), ("decoration-maximized-inactive", "inactive"))):
        body += f'<rect id="{name}-center" x="{400 + i * 40}" y="0" width="24" height="24" fill="{bar[c]}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="120" viewBox="0 0 500 120">{body}</svg>\n'


# ----------------------------------------------------------------- KDE Plasma
def engine():
    """KWin's theme engine: the new one, the old one, or None when it isn't installed."""
    for name in ("org.kde.kwin.aurorae.v2", "org.kde.kwin.aurorae"):
        if any(glob.glob(f"{d}/qt6/plugins/org.kde.kdecoration3/{name}.so") for d in ("/usr/lib", "/usr/lib/*", "/usr/lib64")):
            return name
    return None


def ready():
    return not L.KDE or engine() is not None


def rgb(c):
    return ",".join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5))


def kde_theme(spec):
    bar = bar_colours()
    height = max(spec["size"] + 12, 28)
    edge = max(8, round(spec["radius"] * 0.6))
    rc = {"General": {"ActiveTextColor": rgb(bar["text"]), "InactiveTextColor": rgb(bar["soft"]), "TitleAlignment": "Center",
                      "TitleVerticalAlignment": "Center", "Animation": 0, "ButtonGroupHover": "true"},
          "Layout": {"BorderLeft": 0, "BorderRight": 0, "BorderBottom": 0, "BorderTop": 0, "TitleHeight": height, "TitleEdgeTop": 0,
                     "TitleEdgeBottom": 0, "TitleEdgeLeft": edge, "TitleEdgeRight": edge, "TitleEdgeLeftMaximized": 8,
                     "TitleEdgeRightMaximized": 8, "TitleBorderLeft": 8, "TitleBorderRight": 8,
                     "ButtonWidth": round(spec["size"] * aspect(spec)), "ButtonWidthMenu": max(spec["size"], 16),
                     "ButtonHeight": spec["size"], "ButtonSpacing": 8 if spec["shape"] != "plain" else 14,
                     "ButtonMarginTop": round((height - spec["size"]) / 2), "ButtonMarginTopMaximized": round((height - spec["size"]) / 2),
                     "PaddingLeft": PAD, "PaddingRight": PAD, "PaddingTop": PAD, "PaddingBottom": PAD}}
    files = {"decoration.svg": frame_svg(spec, bar), "close.svg": button_svg("X", spec, bar), "minimize.svg": button_svg("I", spec, bar),
             "maximize.svg": button_svg("A", spec, bar), "restore.svg": button_svg("R", spec, bar)}
    text = "".join(f"[{g}]\n" + "".join(f"{k}={v}\n" for k, v in d.items()) + "\n" for g, d in rc.items())
    name = "devium-windows-" + hashlib.sha1((json.dumps(files, sort_keys=True) + text).encode()).hexdigest()[:8]
    files[name + "rc"] = text
    files["metadata.desktop"] = ("[Desktop Entry]\nName=Devium (made by you)\nX-KDE-PluginInfo-Author=Yeeboein\n"
                                 f"X-KDE-PluginInfo-Name={name}\nX-KDE-PluginInfo-License=GPL-2.0-or-later\n")
    return name, files


def write_files(folder, files):
    os.makedirs(folder, exist_ok=True)
    for f, text in files.items():
        with open(os.path.join(folder, f), "w") as h:
            h.write(text)


def kwin(values):
    for k, v in values.items():
        cmd = ["kwriteconfig6", "--file", "kwinrc", "--group", DECO, "--key", k]
        L.run(cmd + (["--delete"] if v in (None, "") and k not in ("ButtonsOnLeft", "ButtonsOnRight") else [v or ""]))
    q = shutil.which("qdbus6") or shutil.which("qdbus")
    if q:
        L.run([q, "org.kde.KWin", "/KWin", "reconfigure"])


def kde_apply(spec):
    folder = os.path.join(L.DATA, "aurorae", "themes")
    if spec is None:
        before = L.load(MEMO, {})
        if L.kde_get("kwinrc", DECO, "theme").startswith("__aurorae__svg__devium-windows-"):
            back = {"library": "org.kde.breeze", "theme": "Breeze", "ButtonsOnLeft": "M", "ButtonsOnRight": "IAX",
                    "BorderSize": None, "BorderSizeAuto": None}
            back.update({k: before[k] for k in KEYS if k in before})
            kwin(back)
        if os.path.exists(MEMO):
            os.remove(MEMO)
        for old in glob.glob(os.path.join(folder, "devium-windows-*")):
            shutil.rmtree(old, ignore_errors=True)
        return None
    library = engine()
    if not library:
        return "KDE's part for custom title bars (aurorae) isn't installed yet."
    name, files = kde_theme(spec)
    try:
        write_files(os.path.join(folder, name), files)
    except OSError as e:
        return f"The title bars could not be saved ({e.strerror})."
    if not os.path.exists(MEMO):
        L.store(MEMO, {k: L.kde_get("kwinrc", DECO, k) for k in KEYS})
    left, right = (spec["order"], "") if spec["side"] == "left" else ("M", spec["order"])
    kwin({"library": library, "theme": "__aurorae__svg__" + name, "ButtonsOnLeft": left, "ButtonsOnRight": right,
          "BorderSize": "None", "BorderSizeAuto": "false"})
    for old in glob.glob(os.path.join(folder, "devium-windows-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    return None


# ----------------------------------------------------------------- Xfce
def gui():
    from PyQt6.QtGui import QGuiApplication
    if not QGuiApplication.instance():
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        gui.app = QGuiApplication(["devium-look"])


def raster(svg, element, w, h, scale=1):
    """One piece of an SVG as a picture."""
    from PyQt6.QtCore import QByteArray, QRectF
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtSvg import QSvgRenderer
    img = QImage(round(w * scale), round(h * scale), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r = QSvgRenderer(QByteArray(svg.encode()))
    r.render(p, element, QRectF(0, 0, img.width(), img.height())) if element else r.render(p)
    p.end()
    return img


XFCE_BUTTONS = {"close": "X", "hide": "I", "maximize": "A", "maximize-toggled": "R"}


def xfce_theme(spec, folder):
    gui()
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath
    bar = bar_colours()
    height, bw = max(spec["size"] + 12, 28), round(spec["size"] * aspect(spec)) + 8
    os.makedirs(folder, exist_ok=True)

    def save(name, img):
        img.save(os.path.join(folder, name + ".png"))

    def blank(w, h, c):
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(QColor(c))
        return img

    for state in ("active", "inactive"):
        c, r = bar[state], max(spec["radius"], 2)
        for name, flip in (("top-left", False), ("top-right", True)):
            img = blank(r, height, "transparent")
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            shape = QPainterPath()
            shape.addRoundedRect(QRectF(-r if flip else 0, 0, 2 * r, 2 * height), spec["radius"], spec["radius"])
            p.fillPath(shape, QColor(c))
            p.end()
            save(f"{name}-{state}", img)
        for i in range(1, 6):
            save(f"title-{i}-{state}", blank(8, height, c))
        for name in ("left", "right"):
            save(f"{name}-{state}", blank(1, 8, c))
        save(f"bottom-{state}", blank(8, 2, c))
        for name in ("bottom-left", "bottom-right"):
            save(f"{name}-{state}", blank(8, 2, c))
    look = {"active": "active", "inactive": "inactive", "prelight": "hover", "pressed": "pressed"}
    for name, kind in XFCE_BUTTONS.items():
        for state, ours in look.items():
            img = blank(bw, height, bar["inactive" if state == "inactive" else "active"])
            art = button(kind, ours, spec, bar)
            w = 24 * aspect(spec)
            one = raster(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 24">{art}</svg>', "", bw - 8, spec["size"], 4)
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.drawImage(4, (height - spec["size"]) // 2, one.scaled(bw - 8, spec["size"], Qt.AspectRatioMode.IgnoreAspectRatio,
                                                                 Qt.TransformationMode.SmoothTransformation))
            p.end()
            save(f"{name}-{state}", img)
    offset = max(6, round(spec["radius"] * .8))      # a button's background would square off the round corner
    with open(os.path.join(folder, "themerc"), "w") as f:
        f.write(f"active_text_color={bar['text']}\ninactive_text_color={bar['soft']}\nbutton_offset={offset}\nbutton_spacing=0\n"
                "full_width_title=true\nshow_app_icon=false\ntitle_shadow_active=false\ntitle_shadow_inactive=false\n"
                "title_horizontal_offset=4\nmaximized_offset=0\n")


def xfconf(prop, value=None):
    if value is None:
        return L.out(["xfconf-query", "-c", "xfwm4", "-p", "/general/" + prop])
    L.run(["xfconf-query", "-c", "xfwm4", "-p", "/general/" + prop, "-n", "-t", "string", "-s", value])


def xfce_apply(spec):
    themes = os.path.join(L.DATA, "themes")
    if spec is None:
        before = L.load(MEMO, {})
        if xfconf("theme").startswith("devium-windows-"):
            xfconf("theme", before.get("theme") or "Default")
            xfconf("button_layout", before.get("button_layout") or "O|SHMC")
        if os.path.exists(MEMO):
            os.remove(MEMO)
        for old in glob.glob(os.path.join(themes, "devium-windows-*")):
            shutil.rmtree(old, ignore_errors=True)
        return None
    name = "devium-windows-" + hashlib.sha1(json.dumps([spec, bar_colours(), L.accent()], sort_keys=True).encode()).hexdigest()[:8]
    folder = os.path.join(themes, name, "xfwm4")
    xfce_theme(spec, folder)
    if not all(os.path.exists(os.path.join(folder, f"{b}-{s}.png")) for b in XFCE_BUTTONS for s in ("active", "inactive")):
        return "The title bars could not be drawn, so the normal ones stay."
    if not os.path.exists(MEMO):
        L.store(MEMO, {"theme": xfconf("theme"), "button_layout": xfconf("button_layout")})
    letters = "".join({"X": "C", "I": "H", "A": "M"}[c] for c in spec["order"])
    xfconf("button_layout", letters + "|" if spec["side"] == "left" else "|" + letters)
    xfconf("theme", name)
    for old in glob.glob(os.path.join(themes, "devium-windows-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    return None


def apply(spec):
    if L.KDE:
        return kde_apply(spec)
    if L.XFCE:
        return xfce_apply(spec)
    if L.HYPR:
        import look_tweaks
        look_tweaks.hypr_lines("studio-corners", [f"decoration:rounding = {spec['radius'] if spec else 12}"], spec is not None)
        L.run(["hyprctl", "reload"])
    return None


def preview_svg(spec, width=360, height=130):
    """A small window with these buttons and corners."""
    bar = bar_colours()
    h, r = 38, spec["radius"]
    body = (f'<path d="M0 {r}A{r} {r} 0 0 1 {r} 0H{width - r}A{r} {r} 0 0 1 {width} {r}V{height}H0z" fill="{mix(bar["active"], "#000000", 0.12)}"/>'
            f'<path d="M0 {r}A{r} {r} 0 0 1 {r} 0H{width - r}A{r} {r} 0 0 1 {width} {r}V{h}H0z" fill="{bar["active"]}"/>')
    if not L.HYPR:
        s, gap = spec["size"], 14 if spec["shape"] == "plain" else 8
        w = s * aspect(spec)
        total = len(spec["order"]) * (w + gap) - gap
        x = max(10, r * 0.7) if spec["side"] == "left" else width - max(10, r * 0.7) - total
        for i, kind in enumerate(spec["order"]):
            state = "hover" if spec["symbols"] == "hover" and i == 0 else "active"
            body += f'<g transform="translate({x + i * (w + gap):g} {(h - s) / 2:g}) scale({s / 24:g})">{button(kind, state, spec, bar)}</g>'
        body += (f'<text x="{width / 2}" y="{h / 2 + 5}" text-anchor="middle" font-family="Noto Sans" font-size="13" fill="{bar["text"]}">'
                 'My window</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{body}</svg>'
