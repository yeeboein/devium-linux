"""Devium Tools > Dock: a dock you can try right here, and everything you can change about it (dock_options.py). Nothing on your
desktop changes until you press "Use it"."""
import colorsys
import hashlib
import json
import math
import os
import shutil
import subprocess

from PyQt6.QtCore import QPointF, QProcess, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                             QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

import devium_dock as dd
import devium_ui as ui
import dock_options as O
import look_studio as L
import tools_extra as X
from devium_i18n import T
from wrap import Columns

ICONS = "/usr/share/icons/Devium/scalable/"
APPS = ["org.kde.dolphin", "firefox", "konsole", "discord", "spotify"]
PLACES = {"taskbar": "On the dock", "pill": "In a small pill at the top", "archpill": "ArchPill"}


def bar_size(style, e):
    return e["height"] or style["size"] or 64


def normal(style, key, e):
    """What an option is when you leave it alone: its own normal value, or what the dock style has."""
    n = O.NORMAL[key]
    if n is not None and n != "" or key in ("start", "pic", "hide"):
        return n
    shown = dd.look(dd.dressed(style, {**e, key: n})) if style["colour"] else {"fill": "#262c35", "alpha": .85, "line": "#ffffff", "line_alpha": .1, "dark": True}
    size = bar_size(style, e)
    ink, paper = ("#ffffff", "#14171e") if shown["dark"] else ("#1b2026", "#f2f5f9")
    return {"height": style["size"] or 64, "corners": style["corners"], "colour": style["colour"] or "dark", "grow": style["magnify"],
            "glass": round((1 - shown["alpha"]) * 100), "border_see": round(shown["line_alpha"] * 100),
            **{c: style["corners"] if e["corners"] is None else e["corners"] for c in ("corner_tl", "corner_tr", "corner_bl", "corner_br")},
            "ends": 4 + round(dd.radius({**style, "corners": style["corners"] if e["corners"] is None else e["corners"]}, size) * .35),
            "clock_size": 9 if size < 56 else 11, "fill": shown["fill"], "border_colour": shown["line"], "name_ink": ink, "name_fill": paper,
            "mark_colour": ink}.get(key, dd.accent())


CORNERS = ("corner_tl", "corner_tr", "corner_br", "corner_bl")


def four(r, radii):
    """A box where each corner has its own roundness (clockwise from the top left)."""
    tl, tr, br, bl = radii
    path = QPainterPath(QPointF(r.left() + tl, r.top()))
    for x, y, c, start in ((r.right(), r.top(), tr, 90), (r.right(), r.bottom(), br, 0), (r.left(), r.bottom(), bl, 270), (r.left(), r.top(), tl, 180)):
        box = QRectF(x - 2 * c if start in (90, 0) else x, y - 2 * c if start in (0, 270) else y, 2 * c, 2 * c)
        if c > 0:
            path.arcTo(box, start, -90)
        else:
            path.lineTo(x, y)
    path.closeSubpath()
    return path


class Preview(QWidget):
    """The dock as it will be, drawn here. Point at it: the icons grow with the same sums as the real ones (org.devium.growing)."""

    def __init__(self, page):
        super().__init__()
        self.page, self.mouse, self.amount = page, None, 0.0
        self.setMouseTracking(True)
        self.setMinimumSize(280, 230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAccessibleName(T("What your dock looks like"))
        self.wall = QPixmap("/usr/share/wallpapers/Devium/contents/images/1920x1080.jpg")
        self.tick = QTimer(self, interval=16, timeout=self.step)
        self.kept = {}

    def sizeHint(self):
        return QSize(640, 230)

    def mouseMoveEvent(self, e):
        self.mouse = e.position()
        self.tick.start()
        self.update()

    def leaveEvent(self, _e):
        self.mouse = None
        self.tick.start()

    def step(self):
        want = 1.0 if self.mouse is not None and self.on_dock(self.mouse) else 0.0
        by = 16 / max(16, self.page.e["speed"])
        self.amount = min(want, self.amount + by) if want > self.amount else max(want, self.amount - by)
        if self.amount == want:
            self.tick.stop()
        self.update()

    def on_dock(self, at):
        return getattr(self, "bar", QRectF()).adjusted(-4, -4, 4, 4).contains(at)

    def icon(self, name):
        if name not in self.kept:
            pix = QPixmap(name) if name.startswith("/") and not name.endswith(".svg") else QPixmap()
            self.kept[name] = pix if not pix.isNull() else QIcon(name if name.startswith("/") else f"{ICONS}{name}.svg").pixmap(192, 192)
        return self.kept[name]

    def paintEvent(self, _event):
        style, e = self.page.style, self.page.e
        look = dd.dressed(style, e)
        k = dd.look(look) if style["colour"] else {"fill": "#262c35", "alpha": .85, "line": "#ffffff", "line_alpha": .1, "dark": True}
        val = lambda key: self.page.value(key)
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 12, 12)
        p.setClipPath(clip)
        p.fillRect(self.rect(), QColor("#4a6a80"))
        if not self.wall.isNull():
            w = self.wall.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap(0, self.height() - w.height(), w)
        edge, upright = e["edge"], e["edge"] in ("left", "right")
        long, deep = (self.height(), self.width()) if upright else (self.width(), self.height())
        size, islands = bar_size(style, e), style["layout"] == "islands"
        air, ends, gap = min(e["air"], size // 3), val("ends"), 4 + e["spacing"] * 3
        ic = max(16, size - 2 * air - 8)
        clock_px = round(val("clock_size") * 1.35)
        # cells: [kind, picture, length, group]
        cells, group = [], {"start": 0, "apps": 1}
        for part in O.shown(e, self.page.where == "taskbar"):
            g = group.get(part, cells[-1][3] if part == "pic" and cells else 2)
            if cells and g != cells[-1][3] and not islands and cells[-1][0] == "apps" and e["line"]:
                cells.append(["line", None, 9, g])
            if part == "apps":
                cells += [["apps", "apps/" + a, ic, g] for a in APPS]
            elif part == "start":
                cells.append(["start", e["start"] or f"/usr/share/devium/start-button{'' if k['dark'] or not style['colour'] else '-dark'}.png", ic, g])
            elif part == "pic":
                cells.append(["pic", e["pic"], ic * e["pic_size"] / 100, g])
            elif part == "bin":
                cells.append(["bin", "places/user-trash", ic, g])
            elif part == "music":
                cells.append(["music", None, ic if upright else ic * 4, g])
            elif part == "tray":
                cells.append(["tray", None, 58 if not upright else 40, g])
            elif part == "clock":
                cells.append(["clock", None, clock_px * (3 if upright else 7 if e["date"] == "1" else 4.4), g])
            else:
                cells.append(["desktop", None, 8, g])
        between = lambda a, b: gap if a[3] == b[3] or "line" in (a[0], b[0]) else ends * 2 + 8 if islands else gap + 4
        total = sum(c[2] for c in cells) + sum(between(a, b) for a, b in zip(cells, cells[1:])) + 2 * ends
        far = 10 if e["floating"] else 0
        z = min(1.0, (long - 24) / total, (deep - 60) / (size + far))
        length = (long - (2 * far * z)) if e["wide"] else total * z
        start = {"center": (long - length) / 2, "left": 12, "right": long - length - 12}[e["align"]]
        if e["wide"]:
            start = far * z
        elif e["align"] != "center":
            start = max(4, min(long - length - 4, start + e["offset"] * z / 4 * (1 if e["align"] == "left" else -1)))

        def box(along, wide, away, thick):
            """A box this far along the edge and away from it."""
            if edge == "bottom":
                return QRectF(along, deep - away - thick, wide, thick)
            if edge == "top":
                return QRectF(along, away, wide, thick)
            return QRectF(away if edge == "left" else deep - away - thick, along, thick, wide)

        def glass(r, alpha):
            c, line = QColor(k["fill"]), QColor(k["line"])
            c.setAlphaF(alpha)
            line.setAlphaF(k["line_alpha"])
            thick = e["border"] * z
            p.setBrush(c)
            p.setPen(QPen(line, thick) if thick else Qt.PenStyle.NoPen)
            p.drawPath(four(r.adjusted(thick / 2, thick / 2, -thick / 2, -thick / 2), [min(r.width(), r.height()) / 2 * val(c) / 100 for c in CORNERS]))
        self.bar = box(start, length, far * z, size * z)
        if not islands:
            glass(self.bar, k["alpha"])
        x, seen = start + (length - total * z) / 2 + ends * z, []
        if e["wide"] and not upright and len(cells) > 1:
            x = start + ends * z      # KDE puts them from the start of a dock that fills the side
        first = x
        for n, c in enumerate(cells):
            seen.append({"cell": c, "along": x + c[2] * z / 2, "size": c[2] * z, "now": c[2] * z, "push": 0.0, "near": 0.0})
            if islands and (n + 1 == len(cells) or cells[n + 1][3] != c[3]):
                glass(box(first - ends * z, x + c[2] * z - first + 2 * ends * z, far * z, size * z), max(k["alpha"], .8))
                first = x + c[2] * z + (ends * 2 + 8) * z
            x += (c[2] + (between(c, cells[n + 1]) if n + 1 < len(cells) else 0)) * z
        middle = (far + size / 2) * z      # from the edge of the screen
        ink = QColor("#ffffff" if k["dark"] else "#1b2026")
        icons = [s for s in seen if s["cell"][1]]
        best = None
        at = None if self.mouse is None else self.mouse.y() if upright else self.mouse.x()
        if at is not None and icons and self.amount:
            best = min(icons, key=lambda s: abs(s["along"] - at))
            best = best if abs(best["along"] - at) < best["size"] * 1.1 else None
        if best and val("grow"):
            more = min(ic * e["grow_size"] / 100, e["grow_most"]) * z
            for s in icons:
                off = abs(s["along"] - at) / (ic * z * max(.7, e["reach"] + .2))
                near = 0 if off >= 1 else (1 - off) ** 1.5 if e["curve"] == "pointy" else min(1, (1 - off) * 5) if e["curve"] == "flat" else math.cos(off * math.pi / 2) ** 2
                s["near"], s["now"] = near, s["size"] + more * near * self.amount
            if e["push"]:
                short = lambda a, b: max(0, (a["now"] + b["now"]) / 2 + e["big_gap"] * z * self.amount - (b["along"] - a["along"])) * self.amount
                i = icons.index(best)
                for n in range(i - 1, -1, -1):
                    icons[n]["push"] = icons[n + 1]["push"] - short(icons[n], icons[n + 1])
                for n in range(i + 1, len(icons)):
                    icons[n]["push"] = icons[n - 1]["push"] + short(icons[n - 1], icons[n])
        for s in sorted(seen, key=lambda s: s["near"]):
            kind, pic, _w, _g = s["cell"]
            a = s["along"] + s["push"]
            if pic:
                lift = e["lift"] * z * self.amount if s is best and val("grow") else 0
                r = box(a - s["now"] / 2, s["now"], middle - s["size"] / 2 + lift, s["now"])
                if s is best and val("grow") and e["spot"] != "none":
                    c = QColor(val("spot_colour"))
                    c.setAlphaF(e["spot_see"] / 100 * self.amount)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(c)
                    out = r.adjusted(-r.width() * .08, -r.width() * .08, r.width() * .08, r.width() * .08)
                    round_ = out.width() * (.5 if e["spot"] == "circle" else .24)
                    p.drawRoundedRect(out, round_, round_)
                elif s is best and kind == "apps" and e["hover"] and not val("grow"):
                    c = QColor(ink)
                    c.setAlphaF(e["hover"] / 100 * self.amount)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(c)
                    p.drawRoundedRect(r.adjusted(-3, -3, 3, 3), 8, 8)
                p.setOpacity(1 - e["dim"] / 100 * self.amount if best and s is not best and val("grow") else 1)
                pix = self.icon(pic)
                if not pix.isNull():
                    fit = QRectF(QPointF(), pix.size().toSizeF() if hasattr(pix.size(), "toSizeF") else pix.deviceIndependentSize())
                    m = min(r.width() / fit.width(), r.height() / fit.height())
                    p.drawPixmap(QRectF(r.center().x() - fit.width() * m / 2, r.center().y() - fit.height() * m / 2, fit.width() * m, fit.height() * m), pix, QRectF(pix.rect()))
                p.setOpacity(1)
                if pic.endswith("firefox") or pic.endswith("konsole"):
                    self.mark(p, e, box, a, far * z, z, QColor(val("mark_colour")), pic.endswith("firefox"), ic * z)
                if pic.endswith("discord") and e["badge"]:
                    self.badge(p, r, e["badge_size"] / 100, QColor(val("badge_colour")))
            elif kind == "line":
                c = QColor(ink)
                c.setAlphaF(.25)
                p.fillRect(box(a - .5, 1, (far + size * .2) * z, size * .6 * z), c)
            elif kind == "desktop":
                p.setPen(QPen(ink, 1.4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(box(a - 3 * z, 6 * z, middle - ic * z * .3, ic * z * .6), 2, 2)
            elif kind == "music":      # a cover, and two lines of text
                side, left = ic * z * .8, a - s["size"] / 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(ui.ACCENT))
                p.drawRoundedRect(box(a - side / 2 if upright else left, side, middle - side / 2, side), side * .22, side * .22)
                if not upright:
                    c = QColor(ink)
                    for away, wide, see in ((side * .1, 2.6, .9), (-side * .3, 1.8, .5)):
                        c.setAlphaF(see)
                        p.setBrush(c)
                        p.drawRoundedRect(box(left + side * 1.25, ic * z * wide, middle + away, side * .18), 2, 2)
            elif kind == "tray":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(ink)
                for n in (-1, 0, 1):
                    r = box(a + n * s["size"] / 3 - 4 * z, 8 * z, middle - 4 * z, 8 * z)
                    p.drawEllipse(r) if n else p.drawRoundedRect(r, 2, 2)
            elif kind == "clock":
                self.clock(p, e, box(a - s["size"] / 2, s["size"], far * z, size * z), clock_px * z, ink, upright, val("grow"))
        if self.page.where != "taskbar":
            r = QRectF(self.width() - 118, 8, 110, 22)
            glass(r, max(k["alpha"], .5))
            self.clock(p, {**e, "date": "none"}, r, 11, ink, False)
        if best and e["names"] and val("grow"):
            self.name(p, e, val, {"start": T("Start"), "bin": T("Trash"), "pic": T("Your picture")}.get(best["cell"][0]) or
                      best["cell"][1].rsplit("/", 1)[-1].rsplit(".", 1)[-1].title(), box, best, middle, upright, edge, z)

    @staticmethod
    def letters(px, bold):
        f = QFont("Inter")
        f.setPixelSize(max(5, round(px)))
        f.setBold(bool(bold))
        return f

    def clock(self, p, e, r, px, ink, upright, _grow=False):
        hour, end = ("16", "") if e["hours"] == "2" else ("4", " PM")
        text = f"{hour}:20" + (":35" if e["seconds"] == "2" else "") + ("" if upright else end)
        if e["date"] == "1" and not upright:
            text += "  12 Mar"
        if e["date"] == "2":
            text += "\n12 Mar"
        p.setPen(ink)
        p.setFont(self.letters(px, e["clock_bold"]))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, text)

    @staticmethod
    def mark(p, e, box, a, far, z, c, active, ic):
        if e["marks"] == "none":
            return
        big = e["mark_size"] / 100 * z
        p.setPen(Qt.PenStyle.NoPen)
        c.setAlphaF(.95 if active else .55)
        wide = {"dot": (12 if active else 4) * big, "line": ic * .7, "glow": ic}[e["marks"]]
        thick = {"dot": 4, "line": 3, "glow": 9}[e["marks"]] * big
        if e["marks"] == "glow":
            c.setAlphaF(.4 if active else .2)
        p.setBrush(c)
        p.drawRoundedRect(box(a - wide / 2, wide, far + 2 * z, thick), thick / 2, thick / 2)

    def badge(self, p, r, part, c):
        d = r.width() * part
        b = QRectF(r.right() - d, r.top(), d, d)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        p.drawEllipse(b)
        p.setPen(QColor("#16191e" if colorsys.rgb_to_hls(c.redF(), c.greenF(), c.blueF())[1] > .55 else "#ffffff"))
        p.setFont(self.letters(d * .65, True))
        p.drawText(b, Qt.AlignmentFlag.AlignCenter, "3")

    def name(self, p, e, val, text, box, s, middle, upright, edge, z):
        f = self.letters(e["name_size"], e["name_bold"])
        p.setFont(f)
        w, h = p.fontMetrics().horizontalAdvance(text) + 20, e["name_size"] + 11
        away = middle - s["size"] / 2 + s["now"] + (e["lift"] * z + e["name_away"] * z)
        r = box(s["along"] - (h if upright else w) / 2, h if upright else w, away, w if upright else h)
        r.moveLeft(max(2, min(self.width() - r.width() - 2, r.left())))
        r.moveTop(max(2, min(self.height() - r.height() - 2, r.top())))
        paper, ink = QColor(val("name_fill")), QColor(val("name_ink"))
        paper.setAlphaF(e["name_see"] / 100)
        line = QColor(ink)
        line.setAlphaF(.16)
        p.setOpacity(self.amount)
        p.setBrush(paper)
        p.setPen(QPen(line, 1) if e["name_line"] else Qt.PenStyle.NoPen)
        p.drawRoundedRect(r, min(e["name_round"], h / 2), min(e["name_round"], h / 2))
        p.setPen(ink)
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)
        p.setOpacity(1)


# ----------------------------------------------------------------- a trash icon on the desktop
def desktop_folder():
    r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True) if shutil.which("xdg-user-dir") else None
    where = r.stdout.strip() if r else ""
    return where if where and os.path.isdir(where) and where != L.HOME else os.path.join(L.HOME, "Desktop")


def desktop_bins():
    """The trash icons on your desktop, whoever put them there."""
    out, d = [], desktop_folder()
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if f.endswith(".desktop"):
            try:
                if "trash:/" in open(os.path.join(d, f), errors="replace").read(4000):
                    out.append(os.path.join(d, f))
            except OSError:
                pass
    return out


def desktop_bin(on):
    if on and not desktop_bins():
        os.makedirs(desktop_folder(), exist_ok=True)
        with open(os.path.join(desktop_folder(), "trash.desktop"), "w") as f:
            f.write("[Desktop Entry]\nType=Link\nName=Trash\nIcon=user-trash-full\nEmptyIcon=user-trash\nURL=trash:/\n")
    elif not on:      # only the icon: what is in the trash stays there
        for f in desktop_bins():
            os.remove(f)


# ----------------------------------------------------------------- the page
class Option(QWidget):
    """One line: its name, the control, and a small button that puts it back to normal."""

    def __init__(self, page, key):
        import tools_studio as S
        super().__init__()
        self.page, self.key, self.quiet = page, key, False
        name, _normal, self.kind = O.OPTIONS[key]
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 1, 0, 1)
        self.back = QToolButton()
        self.back.setIcon(QIcon.fromTheme("edit-undo"))
        self.back.setAutoRaise(True)
        self.back.setToolTip(T("Back to normal"))
        self.back.clicked.connect(lambda: page.put(key, O.NORMAL[key]))
        if self.kind is bool:
            self.box = QCheckBox(T(name))
            self.box.clicked.connect(self.put)
            lay.addWidget(self.box, 1)
        else:
            text = QLabel(T(name))
            text.setWordWrap(True)
            lay.addWidget(text, 1)
            if isinstance(self.kind, tuple):
                self.box, holder = S.slider(self.kind[0], self.kind[1], self.kind[0], self.kind[2])
                self.box.setMinimumWidth(90)
                self.box.valueChanged.connect(self.put)
            elif isinstance(self.kind, dict):
                self.box = holder = S.picker(self.kind, next(iter(self.kind)))
                self.box.setMinimumWidth(90)
                self.box.currentIndexChanged.connect(lambda _i: self.put(self.box.currentData()))
            elif self.kind == "colour":
                self.box = holder = S.ColourButton("#888888", lambda: self.put(self.box.value))
            else:
                self.box = holder = X.button(T("Choose…"), lambda: page.choose(key), icon="document-open")
            self.box.setAccessibleName(T(name))
            lay.addWidget(holder, 1)
        lay.addWidget(self.back)
        self.show_value()

    def put(self, v):
        if not self.quiet:
            self.page.put(self.key, v)

    def show_value(self):
        self.quiet = True
        now, own = self.page.value(self.key), self.page.e[self.key] != O.NORMAL[self.key]
        if self.kind is bool:
            self.box.setChecked(bool(now))
        elif isinstance(self.kind, tuple):
            self.box.setValue(int(now))
        elif isinstance(self.kind, dict):
            self.box.setCurrentIndex(max(0, self.box.findData(now)))
        elif self.kind == "colour":
            self.box.set(now)
            self.box.setText("" if own else T("Automatic"))
        else:
            self.box.setIcon(QIcon(now) if now else QIcon.fromTheme("document-open"))
        self.back.setEnabled(own)
        self.quiet = False


def make_page(win):
    import tools_studio as S
    page = X.Page(T("Dock"), T("Try it here first: point at the dock in the picture. Your real dock changes when you press Use it, and Undo in Make it yours "
                               "takes it back."))
    page.proc, page.controls, page.quiet = None, {}, False

    def load():
        page.style, page.e, page.where = dd.current(), dd.extras(), dd.bar()
        page.was = (page.style["id"], dict(page.e), page.where)

    def value(key):
        v = page.e[key]
        return normal(page.style, key, page.e) if v is None or v == "" else v
    load()
    page.value = value
    view = Preview(page)

    def show_all():
        view.kept = {k: v for k, v in view.kept.items() if not k.startswith("/")}
        view.update()
        for c in page.controls.values():
            c.show_value()
        changed = (page.style["id"], page.e, page.where) != page.was
        use.setEnabled(changed and page.proc is None)
        back.setEnabled(O.clean(page.e) is not None and page.proc is None)
        page.quiet = True
        styles.setCurrentIndex(max(0, styles.findData(page.style["id"])))
        places.setCurrentIndex(max(0, places.findData(page.where)))
        page.quiet = False

    def put(key, v):
        # what the style has already is not a change of yours
        same = O.NORMAL[key] is None and v == normal(page.style, key, {**page.e, key: None})
        page.e[key] = O.NORMAL[key] if same else O.clean_one(key, v) if v is not None else None
        note.setText("")
        if key == "pic":
            fill_pieces()
        show_all()

    def choose(key):
        f, _x = QFileDialog.getOpenFileName(page, T("Choose a picture"), L.HOME, T("Pictures") + S.PICTURES)
        if f:
            d = os.path.join(L.DATA, "devium")
            os.makedirs(d, exist_ok=True)
            data = open(f, "rb").read()
            mine = os.path.join(d, "start-" + hashlib.sha1(data).hexdigest()[:8] + os.path.splitext(f)[1].lower())
            if not os.path.exists(mine):
                shutil.copyfile(f, mine)
            put(key, mine)
        return bool(f)
    page.put, page.choose = put, choose

    # ---- the picture, the style and the buttons
    styles = S.picker({s["id"]: s["name"] for s in [dd.ORIGINAL] + dd.everything()}, page.style["id"])
    kinds = {k: v for k, v in PLACES.items() if k != "archpill" or dd.archpill_ok() or page.where == "archpill"}
    places = S.picker(kinds, page.where)

    def new_style(_i):
        s = dd.find(styles.currentData() or "")
        if s and not page.quiet and s["id"] != page.style["id"]:
            page.style = s
            page.e.update({k: O.NORMAL[k] for k in dd.OWN})      # a new style starts fresh, as devium-dock does it
            show_all()

    def new_place(_i):
        if not page.quiet:
            page.where = places.currentData()
            show_all()
    styles.currentIndexChanged.connect(new_style)
    places.currentIndexChanged.connect(new_place)

    def work(steps):
        """[(program, arguments), ...] one after the other, in the background."""
        page.proc = p = QProcess(page)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        note.setText(T("Working…"))
        use.setEnabled(False)
        back.setEnabled(False)

        def finished(code=1, _status=None):
            if page.proc is not p:
                return
            out = bytes(p.readAll()).decode(errors="replace")
            page.proc = None
            if code == 0 and steps[1:]:
                return work(steps[1:])
            load()
            fill_pieces()
            show_all()
            note.setText(T("Done!") if code == 0 else S.problem_of(out) or T("That didn't work."))
        p.finished.connect(finished)
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and finished())
        p.start(*steps[0])

    def use_it():
        steps = []
        dock = os.path.join(L.LIB, "devium_dock.py")
        if page.style["id"] != page.was[0]:
            steps.append(("python3", [dock, page.style["id"]]))
        if O.clean(page.e) != O.clean(page.was[1]) or steps:
            steps.append(("python3", [S.STUDIO, "set", "dock_extras", json.dumps(O.clean(page.e))]))
        if page.where != page.was[2]:
            steps.append(("python3", [dock, "pill", {"pill": "on", "taskbar": "off"}.get(page.where, page.where)]))
        if steps and page.proc is None:
            work(steps)

    def all_normal():
        page.e.clear()
        page.e.update({k: list(v) if isinstance(v, list) else v for k, v in O.NORMAL.items()})
        fill_pieces()
        show_all()
        note.setText(T("This is the normal dock. Press Use it to have it."))
    use = X.button(T("Use it"), use_it, True, "dialog-ok")
    back = X.button(T("Everything back to normal"), all_normal, icon="edit-undo")
    note = X.label("", "subtitle")
    page.add(X.card(view, X.row(QLabel(T("Style:")), styles, use, back), note))

    # ---- one part at a time
    bar = QWidget()
    row = X.row()
    row.setContentsMargins(0, 0, 0, 0)
    bar.setLayout(row)
    group, parts = QButtonGroup(page), []
    holder = QWidget()
    inside = QVBoxLayout(holder)
    inside.setContentsMargins(0, 0, 0, 0)

    def show_part(n):
        for i, w in enumerate(parts):
            w.setVisible(i == n)
    group.idClicked.connect(show_part)
    pieces = QListWidget()
    pieces.setObjectName("plain")
    pieces.setIconSize(QSize(22, 22))
    pieces.setSpacing(3)
    pieces.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    pieces.setDefaultDropAction(Qt.DropAction.MoveAction)
    pieces.setAccessibleName(T("What's on the dock"))
    look = {"start": "start-here", "pic": "image-x-generic", "apps": "applications-all", "bin": "user-trash", "music": "multimedia-player", "tray": "network-wireless",
            "clock": "clock", "desktop": "user-desktop"}
    flag = {"start": "start_on", "bin": "bin", "music": "music", "tray": "tray", "clock": "clock", "desktop": "desktop"}

    def fill_pieces():
        page.quiet = True
        pieces.clear()
        for key in page.e["order"]:
            it = QListWidgetItem(QIcon.fromTheme(look[key]), T(O.PIECES[key]))
            it.setData(Qt.ItemDataRole.UserRole, key)
            flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDragEnabled
            if key != "apps":
                it.setFlags(flags | Qt.ItemFlag.ItemIsUserCheckable)
                it.setCheckState(Qt.CheckState.Checked if page.e[flag.get(key, "pic")] else Qt.CheckState.Unchecked)
            else:
                it.setFlags(flags)
            pieces.addItem(it)
        pieces.setFixedHeight(sum(pieces.sizeHintForRow(i) + 6 for i in range(pieces.count())) + 2 * pieces.frameWidth() + 4)
        page.quiet = False

    def ticked(it):
        if page.quiet:
            return
        key, on = it.data(Qt.ItemDataRole.UserRole), it.checkState() == Qt.CheckState.Checked
        if key == "pic":
            QTimer.singleShot(0, lambda: (on and choose("pic")) or put("pic", ""))      # not in the middle of the click
        elif key in flag and on != page.e[flag[key]]:
            page.e[flag[key]] = on
            show_all()

    def moved(*_a):
        if not page.quiet:
            page.e["order"] = O.clean_one("order", [pieces.item(i).data(Qt.ItemDataRole.UserRole) for i in range(pieces.count())])
            show_all()

    def shift(by):
        n, to = pieces.currentRow(), pieces.currentRow() + by
        if n >= 0 and 0 <= to < pieces.count():
            page.quiet = True
            pieces.insertItem(to, pieces.takeItem(n))
            pieces.setCurrentRow(to)
            page.quiet = False
            moved()
    pieces.itemChanged.connect(ticked)
    pieces.model().rowsMoved.connect(lambda *_a: QTimer.singleShot(0, moved))
    desk = QCheckBox(T("A trash icon on the desktop too"))
    desk.clicked.connect(desktop_bin)
    for n, (title, icon, options) in enumerate(O.SECTIONS):
        b = QPushButton(QIcon.fromTheme(icon), T(title))
        b.setCheckable(True)
        b.setChecked(n == 0)
        group.addButton(b, n)
        row.addWidget(b)
        cols = Columns(least=330, most=2, gap=6)
        for key in options:
            page.controls[key] = cols.add(Option(page, key))
        things = [X.label(T(title), "h2")]
        if n == 0:
            up, down = X.button("", lambda: shift(-1), icon="go-up"), X.button("", lambda: shift(1), icon="go-down")
            up.setToolTip(T("Move it to the front"))
            down.setToolTip(T("Move it to the end"))
            things += [X.label(T("Tick what you want, and drag it to where you want it. The trash is off until you tick it."), "subtitle"), pieces, X.row(up, down, desk),
                       X.row(QLabel(T("Clock, Wi-Fi and sound:")), places)]
        if title == "Place":
            things.append(X.label(T("On the left and right side, the names of open apps and the clock take more room."), "subtitle"))
        if title == "Growing icons":
            things.append(X.label(T("Icons grow on every panel you have, not only on the Devium dock."), "subtitle"))
        things.append(cols)
        if title == "What's on it":
            things.append(X.row(X.button(T("Pictures for your apps…"), lambda: S.Apps(S_page()).exec(), icon="preferences-desktop-emoticons")))
        parts.append(X.card(*things))
        inside.addWidget(parts[-1])
    S_page = lambda: win.pages["yours"] if "yours" in getattr(win, "pages", {}) else page
    show_part(0)
    page.add(bar)
    page.add(holder)
    page.add(X.label(T("You can also right-click the dock and pick Enter Edit Mode: there it is called Dock."), "subtitle"))
    page.finish()
    fill_pieces()
    show_all()

    def on_show():
        """The dock may have been changed somewhere else since; what you are trying out here stays."""
        desk.setChecked(bool(desktop_bins()))
        if page.proc is None and (page.style["id"], page.e, page.where) == page.was:
            load()
            fill_pieces()
            show_all()
    page.on_show, page.preview = on_show, view
    return page
