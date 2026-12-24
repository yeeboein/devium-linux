"""Pointers in your own colours, drawn by Devium (Devium Tools > Make it yours > Pointer).

They are written as a normal pointer theme in ~/.local/share/icons, so every desktop and app can use them.
"""
import glob
import hashlib
import json
import math
import os
import shutil
import struct

import look_studio as L

SHAPES = {"classic": "Classic arrow", "modern": "Modern arrow", "chunky": "Chunky arrow"}
COLOURS = {"accent": "Your accent colour", "white": "White with an accent edge", "dark": "Dark with an accent edge",
           "black": "Black with a white edge"}
SIZES = {24: "Normal", 32: "Bigger", 48: "Big", 64: "Huge"}
START = {"shape": "modern", "colour": "accent", "size": 24}
MEMO = os.path.join(L.CONFIG, "pointer-before.json")

# our drawing -> every name apps ask for (the long ones are what older Qt and GTK apps use)
NAMES = {
    "arrow": "default left_ptr top_left_arrow",
    "help": "help question_arrow whats_this left_ptr_help d9ce0ab605698f320427677b458ad60b 5c6cd98b3f3ebcb1f9c7f1c204630408",
    "hand": "pointer pointing_hand hand1 hand2 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106",
    "text": "text xterm ibeam", "vtext": "vertical-text", "wait": "wait watch",
    "progress": "progress left_ptr_watch half-busy 3ecb610c1bf2410f44200f48c40d3599 00000000000000020006000e7e9ffc3f "
                "08e8e1c95fe2fc01f976f1e063a24ccd",
    "cross": "crosshair cross tcross cross_reverse diamond_cross", "cell": "cell plus",
    "move": "move fleur all-scroll size_all", "grab": "grab openhand hand", "grabbing": "grabbing closedhand dnd-move dnd-none",
    "no": "not-allowed no-drop crossed_circle forbidden dnd-no-drop circle 03b6e0fcb3499374a867c041f52298f0",
    "copy": "copy dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8",
    "link": "alias link dnd-link 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8", "menu": "context-menu",
    "ew": "ew-resize e-resize w-resize size_hor sb_h_double_arrow h_double_arrow left_side right_side 028006030e0e7ebffc7f7070c0600140",
    "ns": "ns-resize n-resize s-resize size_ver sb_v_double_arrow v_double_arrow double_arrow top_side bottom_side "
          "00008160000006810000408080010102",
    "nwse": "nwse-resize nw-resize se-resize size_fdiag bd_double_arrow top_left_corner bottom_right_corner c7088f0f3e6c8088236ef8e1e3e70000",
    "nesw": "nesw-resize ne-resize sw-resize size_bdiag fd_double_arrow top_right_corner bottom_left_corner fcf1c3c7cd4491d801f1e1c78f100000",
    "col": "col-resize split_h 14fef782d02440884392942c11205230", "row": "row-resize split_v 2870a09082c103050810ffdffffe0204",
    "up": "up-arrow up_arrow", "zoomin": "zoom-in", "zoomout": "zoom-out",
}


ICONS = os.path.expanduser("~/.icons")      # the one folder every desktop and toolkit searches for pointers


def clean(v):
    shape, colour, size = L.choice(v.get("shape"), SHAPES), L.choice(v.get("colour"), COLOURS), v.get("size")
    return {"shape": shape or START["shape"], "colour": colour or START["colour"], "size": size if isinstance(size, int) and size in SIZES else 24}


def ink(spec):
    """(inside, edge)"""
    a = L.accent()[0]
    r, g, b = (int(a[i:i + 2], 16) for i in (1, 3, 5))
    bright = 0.2126 * r + 0.7152 * g + 0.0722 * b > 150
    return {"accent": (a, "#1b2026" if bright else "#ffffff"), "white": ("#ffffff", a if not bright else "#%02x%02x%02x" % (r * 6 // 10, g * 6 // 10, b * 6 // 10)),
            "dark": ("#1b2026", a), "black": ("#0a0a0c", "#ffffff")}[spec["colour"]]


def poly(points, close=True):
    from PyQt6.QtCore import QPointF
    from PyQt6.QtGui import QPainterPath
    p = QPainterPath(QPointF(*points[0]))
    for q in points[1:]:
        p.lineTo(QPointF(*q))
    if close:
        p.closeSubpath()
    return p


def turn(path, degrees):
    from PyQt6.QtGui import QTransform
    return QTransform().translate(16, 16).rotate(degrees).translate(-16, -16).map(path)


def shapes(spec):
    """{name: ([paths], hot spot x, y)} on a 32 x 32 grid."""
    from PyQt6.QtCore import QPointF, QRectF
    from PyQt6.QtGui import QPainterPath
    arrow = {"classic": [(5, 3), (5, 24), (10, 19.6), (13.6, 27.6), (17.2, 26), (13.7, 18.2), (20.4, 18.2)],
             "modern": [(5, 3), (9.4, 24.5), (13.8, 16.2), (22.6, 12.8)],
             "chunky": [(5, 3), (5, 26), (12, 20.6), (22.5, 20)]}[spec["shape"]]
    a = poly(arrow)

    def box(*r, radius=0):
        p = QPainterPath()
        p.addRoundedRect(QRectF(*r), radius, radius)
        return p

    def oval(x, y, r):
        p = QPainterPath()
        p.addEllipse(QPointF(x, y), r, r)
        return p

    def ring(x, y, r, w):
        return oval(x, y, r).subtracted(oval(x, y, r - w))

    two = poly([(3, 16), (9, 10), (9, 14.4), (23, 14.4), (23, 10), (29, 16), (23, 22), (23, 17.6), (9, 17.6), (9, 22)])
    plus = box(14.4, 5, 3.2, 22, radius=1).united(box(5, 14.4, 22, 3.2, radius=1))
    small_plus = box(24, 19, 2.6, 9, radius=.6).united(box(20.8, 22.2, 9, 2.6, radius=.6))
    palm = box(9, 15, 14, 12, radius=5)
    fingers = [box(9 + i * 3.5, 6.6 - (0.9 if i in (1, 2) else 0), 3.3, 13, radius=1.65) for i in range(4)]
    thumb = turn(box(7.5, 15.5, 3.4, 10, radius=1.7), -32)
    hand = palm.united(thumb)
    for f in fingers:
        hand = hand.united(f)
    point = palm.united(thumb).united(box(11, 4, 3.6, 15, radius=1.8)).united(box(14.2, 11, 3.2, 8, radius=1.6)).united(
        box(17, 11.6, 3.2, 8, radius=1.6)).united(box(19.8, 12.6, 3.2, 8, radius=1.6))
    fist = palm.united(box(8.8, 12, 14.4, 9, radius=3.4)).united(turn(box(8.4, 17, 3.4, 7, radius=1.7), -32))
    beam = box(14.8, 6, 2.4, 20, radius=1).united(box(11.4, 5, 9.2, 2.4, radius=1)).united(box(11.4, 24.6, 9.2, 2.4, radius=1))
    lens = ring(14, 14, 9, 2.8).united(turn(box(14.4, 25.2, 3.2, 8.4, radius=1.6), -45))
    split = two.united(box(14.9, 5, 2.2, 22, radius=1))
    q = QPainterPath()
    q.addText(QPointF(19.5, 28), _font(13), "?")
    move = poly([(16, 3), (20.4, 8), (17.6, 8), (17.6, 14.4), (24, 14.4), (24, 11.6), (29, 16), (24, 20.4), (24, 17.6), (17.6, 17.6),
                 (17.6, 24), (20.4, 24), (16, 29), (11.6, 24), (14.4, 24), (14.4, 17.6), (8, 17.6), (8, 20.4), (3, 16), (8, 11.6),
                 (8, 14.4), (14.4, 14.4), (14.4, 8), (11.6, 8)])
    menu = box(17, 18, 12, 11, radius=2).subtracted(box(19, 20.6, 8, 1.6)).subtracted(box(19, 24.4, 8, 1.6))
    link = turn(poly([(9, 16), (17, 9), (17, 13), (23, 13), (23, 19), (17, 19), (17, 23)]), 135)
    from PyQt6.QtGui import QTransform
    link = QTransform().translate(16, 15).scale(.55, .55).map(link)
    slash = turn(box(14.6, 7, 2.8, 18), 45)
    return {
        "arrow": ([a], *arrow[0]), "help": ([a, q], *arrow[0]), "hand": ([point], 12.8, 4.4), "text": ([beam], 16, 16),
        "vtext": ([turn(beam, 90)], 16, 16), "cross": ([plus.subtracted(box(14.8, 14.8, 2.4, 2.4))], 16, 16),
        "cell": ([box(13, 6, 6, 20, radius=1).united(box(6, 13, 20, 6, radius=1))], 16, 16), "move": ([move], 16, 16),
        "grab": ([hand], 16, 16), "grabbing": ([fist], 16, 17), "no": ([ring(16, 16, 11.5, 3).united(slash)], 16, 16),
        "copy": ([a, small_plus], *arrow[0]), "link": ([a, link], *arrow[0]), "menu": ([a, menu], *arrow[0]),
        "ew": ([two], 16, 16), "ns": ([turn(two, 90)], 16, 16), "nwse": ([turn(two, 45)], 16, 16), "nesw": ([turn(two, -45)], 16, 16),
        "col": ([split], 16, 16), "row": ([turn(split, 90)], 16, 16), "up": ([turn(poly([(4, 16), (13, 8), (13, 13), (28, 13), (28, 19), (13, 19), (13, 24)]), 90)], 16, 4),
        "zoomin": ([lens, box(12.9, 10, 2.2, 8).united(box(10, 12.9, 8, 2.2))], 14, 14), "zoomout": ([lens, box(10, 12.9, 8, 2.2)], 14, 14),
        "wait": ([], 16, 16), "progress": ([a], *arrow[0]),
    }


def _font(size):
    from PyQt6.QtGui import QFont
    f = QFont("Noto Sans")
    f.setPixelSize(size)
    f.setWeight(QFont.Weight.Black)
    return f


def draw(name, drawing, size, colours, turned=0.0):
    """One picture of one pointer."""
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QBrush, QColor, QImage, QPainter, QPen
    inside, edge = colours
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 32, size / 32)
    thick = 2.6 if name not in ("text", "vtext", "cross") else 1.8
    for path in drawing:
        shadow = QColor(0, 0, 0, 45)
        p.translate(.5, .9)
        p.strokePath(path, QPen(shadow, thick + .6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.translate(-.5, -.9)
        p.strokePath(path, QPen(QColor(edge), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.fillPath(path, QBrush(QColor(inside)))
    if name in ("wait", "progress"):
        x, y, r = (16, 16, 9.5) if name == "wait" else (23.5, 23, 5.4)
        box = QRectF(x - r, y - r, 2 * r, 2 * r)
        w = r * .42
        p.setPen(QPen(QColor(edge), w + 2))
        p.drawEllipse(QPointF(x, y), r, r)
        soft = QColor(inside)
        soft.setAlphaF(.35)
        p.setPen(QPen(soft, w))
        p.drawEllipse(QPointF(x, y), r, r)
        p.setPen(QPen(QColor(inside), w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(box, round(-turned * 360 * 16) + 90 * 16, -110 * 16)
    p.end()
    return img


def xcursor(frames):
    """The file format every Linux desktop reads: [(nominal size, picture, hot x, hot y, milliseconds)]."""
    toc, body, at = b"", b"", 16 + 12 * len(frames)
    for size, img, hx, hy, delay in frames:
        bits = img.constBits()
        bits.setsize(img.sizeInBytes())
        chunk = struct.pack("<9I", 36, 0xFFFD0002, size, 1, img.width(), img.height(), hx, hy, delay) + bytes(bits)
        toc += struct.pack("<3I", 0xFFFD0002, size, at)
        body += chunk
        at += len(chunk)
    return b"Xcur" + struct.pack("<3I", 16, 0x10000, len(frames)) + toc + body


def build(spec):
    """Write the theme and return its name."""
    import look_windows
    look_windows.gui()
    colours = ink(spec)
    name = "Devium-pointer-" + hashlib.sha1(json.dumps([1, spec["shape"], colours]).encode()).hexdigest()[:8]
    folder = os.path.join(ICONS, name)
    if os.path.exists(os.path.join(folder, "index.theme")):
        return name
    os.makedirs(os.path.join(folder, "cursors"), exist_ok=True)
    for ours, (paths, hx, hy) in shapes(spec).items():
        frames = []
        for size in (24, 32, 48, 64, 96):
            for i in range(12 if ours in ("wait", "progress") else 1):
                frames.append((size, draw(ours, paths, size, colours, i / 12), min(size - 1, round(hx * size / 32)),
                               min(size - 1, round(hy * size / 32)), 70 if ours in ("wait", "progress") else 0))
        first, *rest = NAMES[ours].split()
        with open(os.path.join(folder, "cursors", first), "wb") as f:
            f.write(xcursor(frames))
        for alias in rest:
            path = os.path.join(folder, "cursors", alias)
            if not os.path.lexists(path):
                os.symlink(first, path)
    with open(os.path.join(folder, "index.theme"), "w") as f:      # last: a half-written theme is never used
        f.write(f"[Icon Theme]\nName=Devium pointer\nComment=Made by you in Devium Tools\nInherits=breeze_cursors,Adwaita\n")
    return name


def use(name, size):
    if L.KDE:
        r = L.run(["plasma-apply-cursortheme", name, "--size", str(size)])
        if r is None or r.returncode:
            L.run(["plasma-apply-cursortheme", name])
            L.run(["kwriteconfig6", "--notify", "--file", "kcminputrc", "--group", "Mouse", "--key", "cursorSize", str(size)])
    elif L.XFCE:
        L.run(["xfconf-query", "-c", "xsettings", "-p", "/Gtk/CursorThemeName", "-n", "-t", "string", "-s", name])
        L.run(["xfconf-query", "-c", "xsettings", "-p", "/Gtk/CursorThemeSize", "-n", "-t", "int", "-s", str(size)])
    elif L.HYPR:
        import look_tweaks
        look_tweaks.hypr_lines("studio-pointer", [f"env = XCURSOR_THEME,{name}", f"env = XCURSOR_SIZE,{size}"], True)
        L.run(["hyprctl", "setcursor", name, str(size)])
        L.run(["gsettings", "set", "org.gnome.desktop.interface", "cursor-theme", name])
        L.run(["gsettings", "set", "org.gnome.desktop.interface", "cursor-size", str(size)])
        L.gtk_setting("gtk-cursor-theme-name", name)
        L.gtk_setting("gtk-cursor-theme-size", size)


def now():
    if L.KDE:
        return {"name": L.kde_get("kcminputrc", "Mouse", "cursorTheme") or "breeze_cursors",
                "size": L.kde_get("kcminputrc", "Mouse", "cursorSize") or "24"}
    if L.XFCE:
        q = lambda p: L.out(["xfconf-query", "-c", "xsettings", "-p", p])
        return {"name": q("/Gtk/CursorThemeName") or "Adwaita", "size": q("/Gtk/CursorThemeSize") or "24"}
    return {"name": "Adwaita", "size": "24"}


def apply(spec):
    if spec is None:
        before = L.load(MEMO, {}) or {"name": "breeze_cursors" if L.KDE else "Adwaita", "size": "24"}
        if L.HYPR:
            import look_tweaks
            look_tweaks.hypr_lines("studio-pointer", [], False)
        use(before["name"], before["size"] if str(before["size"]).isdigit() else 24)
        if L.HYPR:
            look_tweaks.hypr_lines("studio-pointer", [], False)
        if os.path.exists(MEMO):
            os.remove(MEMO)
        name = ""
    else:
        name = build(spec)
        if not os.path.exists(MEMO):
            L.store(MEMO, now())
        use(name, spec["size"])
    for old in glob.glob(os.path.join(ICONS, "Devium-pointer-*")):
        if os.path.basename(old) != name:
            shutil.rmtree(old, ignore_errors=True)
    return None
