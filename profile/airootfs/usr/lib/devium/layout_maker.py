"""Devium Tools > Make it yours > Layout maker: a small picture of your screen that you build by dragging things around.

Nothing changes on the real desktop until you press "Use this layout". The work is done by devium_layout.py.
"""
import copy
import json

from PyQt6.QtCore import QMimeData, QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDrag, QIcon, QImageReader, QLinearGradient, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem, QMenu, QMessageBox,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

import devium_layout as M
import look_studio as L
import tools_extra as X
import tools_studio as S
from devium_i18n import T

K, V = M.K, M.V
STRETCHY = (K + "panelspacer", K + "taskmanager")
WIDE = {V + "dock": 3, V + "nowplaying": 3, K + "icontasks": 3, K + "systemtray": 2.4, K + "digitalclock": 2, K + "pager": 1.6, K + "appmenu": 3, K + "mediacontroller": 1.2,
        K + "lock_logout": 1.6, K + "marginsseparator": .45, V + "dockgap": .5, V + "growing": .5}
MIME = "application/x-devium-widget"


def name_of(t):
    return T(M.ITEMS[t][0]) if t in M.ITEMS else t.split(".")[-1].replace("_", " ").replace("-", " ").capitalize()


def icon_of(t):
    return QIcon.fromTheme(M.ITEMS[t][1] if t in M.ITEMS else "preferences-desktop-plasma", QIcon.fromTheme("application-x-executable"))


class Scene:
    """Where everything goes in a picture of w by h of a screen of 1600 by 1000."""

    def __init__(self, layout, w, h, least=0):
        self.w, self.h, self.bars = w, h, []
        scale, used = w / 1600, {"top": 0, "bottom": 0, "left": 0, "right": 0}
        ends = {e: sum(max(b["size"] * scale, least) + (b["float"] and 10 * scale) for b in layout["bars"] if b["edge"] == e and b["length"] == "fill")
                for e in ("top", "bottom")}      # bars at the sides stop where these begin
        for b in layout["bars"]:
            side = b["edge"] in ("left", "right")
            whole, thick = (h if side else w), max(b["size"] * scale, least)
            gap = 5 * scale * 2 if b["float"] else 0
            cells = [thick * WIDE.get(t, 1) for t in b["items"]]
            want = sum(0 if t == K + "panelspacer" else c for t, c in zip(b["items"], cells)) + thick * .5
            long = {"fit": min(max(want, thick * 2), whole), "fill": whole, "custom": whole * b["percent"] / 100}[b["length"]] - gap * 2
            if side and b["length"] == "fill":
                long -= ends["top"] + ends["bottom"]
            loose = [i for i, t in enumerate(b["items"]) if t in STRETCHY]
            left = long - thick * .5 - sum(c for i, c in enumerate(cells) if i not in loose)
            for i in loose:
                cells[i] = max(left / len(loose), thick * .5)
            total = sum(cells) + thick * .5
            if total > long:
                cells = [c * long / total for c in cells]
            start = {"left": gap, "center": (whole - long) / 2, "right": whole - long - gap}[b["align"]]
            if side and b["length"] == "fill":
                start = ends["top"] + gap
            off = used[b["edge"]] + gap
            used[b["edge"]] = off + thick
            across = off if b["edge"] in ("top", "left") else (w if side else h) - off - thick
            rect = QRectF(across, start, thick, long) if side else QRectF(start, across, long, thick)
            at, places = start + min(thick * .25, long * .1), []
            for c in cells:
                places.append(QRectF(across, at, thick, c) if side else QRectF(at, across, c, thick))
                at += c
            self.bars.append((rect, places, side))
        self.desk = [QRectF(d["x"] * w / 100, d["y"] * h / 100, d["cx"] * w / 100, d["cy"] * h / 100) for d in layout["desk"] or []]


HANDLES = [(0, 0), (.5, 0), (1, 0), (0, .5), (1, .5), (0, 1), (.5, 1), (1, 1)]      # corners and edges to pull


def grip(r, hx, hy):
    return QPointF(r.left() + r.width() * hx, r.top() + r.height() * hy)


def paint(p, layout, w, h, least=0, chosen=None, names=False, wall=None, more=()):
    s = Scene(layout, w, h, least)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor("#3b4d66"))
    g.setColorAt(1, QColor("#8a93b8"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(0, 0, w, h), 8, 8)
    if wall is not None:
        p.drawPixmap(QRectF(0, 0, w, h), wall, QRectF(wall.rect()))
    mark = QPen(QColor("#ffffff"), 2)

    def draw(t, r, big=False):
        side = max(min(r.width(), r.height()) * (.4 if big else .62), 3)
        if t == K + "panelspacer":
            if least:
                p.setPen(QPen(QColor(255, 255, 255, 110), 1, Qt.PenStyle.DashLine))
                m = r.center()
                along = r.width() > r.height()
                p.drawLine(QPointF(r.left() + 4, m.y()) if along else QPointF(m.x(), r.top() + 4),
                           QPointF(r.right() - 4, m.y()) if along else QPointF(m.x(), r.bottom() - 4))
            return
        if t in (K + "marginsseparator", V + "dockgap"):
            p.setPen(QPen(QColor(255, 255, 255, 130), 1))
            m, e = r.center(), side / 2
            p.drawLine(QPointF(m.x(), m.y() - e), QPointF(m.x(), m.y() + e))
            return
        if t in (V + "dock", K + "icontasks", K + "taskmanager"):
            p.setPen(Qt.PenStyle.NoPen)
            along, flat = r.width() >= r.height(), t.endswith("taskmanager") and r.width() > r.height()
            step = (r.width() if along else r.height()) / 3
            for i, c in enumerate(("#8fb4d8", "#b3a8e0", "#e8cd96")):
                p.setBrush(QColor(c))
                q = QRectF(r.left() + step * i, r.top(), step, r.height()) if along else QRectF(r.left(), r.top() + step * i, r.width(), step)
                b = QRectF(0, 0, step * .9 if flat else min(side, step * .8), side if not flat else side * .8)
                b.moveCenter(q.center())
                p.drawRoundedRect(b, side * .25, side * .25)
            return
        pic = icon_of(t).pixmap(QSize(int(side * 2) + 1, int(side * 2) + 1))
        spot = QRectF(0, 0, side, side)
        spot.moveCenter(r.center() - QPointF(0, r.height() * .12 if big else 0))
        if not pic.isNull():
            p.drawPixmap(spot, pic, QRectF(pic.rect()))
        elif not big:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 190))
            p.drawEllipse(spot.adjusted(side * .15, side * .15, -side * .15, -side * .15))

    for i, (d, r) in enumerate(zip(layout["desk"] or [], s.desk)):
        p.setPen(mark if chosen == ("desk", i) or i in more else Qt.PenStyle.NoPen)
        p.setBrush(QColor(20, 24, 32, 150))
        p.drawRoundedRect(r, 7, 7)
        draw(d["w"], r, True)
        if names:
            p.setPen(QColor("#ffffff"))
            p.drawText(r.adjusted(4, r.height() * .6, -4, 0), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, name_of(d["w"]))
            if chosen == ("desk", i) and not more:      # drag these to change the size
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#ffffff"))
                for hx, hy in HANDLES:
                    p.drawEllipse(grip(r, hx, hy), 4.5, 4.5)
    for i, (r, places, _side) in enumerate(s.bars):
        b = layout["bars"][i]
        p.setPen(mark if chosen == ("bar", i) else Qt.PenStyle.NoPen)
        p.setBrush(QColor(20, 24, 32, {"opaque": 255, "adaptive": 215, "translucent": 150}[b["opacity"]]))
        round_ = min(r.width(), r.height()) * .3 if b["float"] else 0
        p.drawRoundedRect(r, round_, round_)
        for j, (t, q) in enumerate(zip(b["items"], places)):
            if chosen == ("item", i, j):
                p.setPen(QPen(QColor("#ffffff"), 1.5))
                p.setBrush(QColor(255, 255, 255, 60))
                p.drawRoundedRect(q.adjusted(1, 1, -1, -1), 5, 5)
            draw(t, q)
    return s


def thumbnail(layout, w=112, h=70):
    pix = QPixmap(w * 2, h * 2)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    paint(p, layout, w, h)
    p.end()
    return pix


class Screen(QWidget):
    """The picture of the screen. Drag things from the list onto it, and drag what is on it."""
    changed = pyqtSignal()
    picked = pyqtSignal()

    def __init__(self, layout):
        super().__init__()
        self.layout_, self.chosen, self.hold, self.target = layout, None, None, None
        self.more = set()                       # more than one thing on the desktop: their numbers
        self.lines = []                         # where it snaps to right now: [("x" or "y", place)]
        self.was, self.past, self.future, self.copied = copy.deepcopy(layout), [], [], []
        self.wall, self.wall_of = None, ""
        self.setMinimumSize(480, 300)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(T("Picture of your screen"))

    def heightForWidth(self, w):
        return round(w * 10 / 16)

    def hasHeightForWidth(self):
        return True

    def scene(self):
        return Scene(self.layout_, self.width(), self.height(), 24)

    # ---- what is where
    def hit(self, pos):
        s = self.scene()
        for i, (r, places, _side) in reversed(list(enumerate(s.bars))):
            if r.contains(pos):
                return next((("item", i, j) for j, q in enumerate(places) if q.contains(pos)), ("bar", i))
        return next((("desk", i) for i in reversed(range(len(s.desk))) if s.desk[i].adjusted(0, 0, 6, 6).contains(pos)), None)

    def slot(self, pos, near=14):
        """(bar, place in it) under the mouse, or None for the desktop."""
        for i, (r, places, side) in enumerate(self.scene().bars):
            if r.adjusted(-near, -near, near, near).contains(pos):
                at = pos.y() if side else pos.x()
                return i, sum(1 for q in places if (q.center().y() if side else q.center().x()) < at)
        return None

    def edge(self, pos):
        far = {"left": pos.x() / self.width(), "right": 1 - pos.x() / self.width(), "top": pos.y() / self.height(), "bottom": 1 - pos.y() / self.height()}
        return min(far, key=far.get)

    def place(self, t, pos):
        """Put a new widget where it was dropped. Returns False if it can't go there."""
        here = self.slot(pos)
        if here and t not in M.DESK_ONLY:
            i, j = here
            self.layout_["bars"][i]["items"].insert(j, t)
            self.chosen = ("item", i, j)
        elif t not in M.BAR_ONLY:
            cx, cy = (24, 26) if t in M.DESK_ONLY or t.endswith(".nowplaying") else (16, 20)
            self.layout_["desk"] = (self.layout_["desk"] or []) + [
                {"w": t, "cx": cx, "cy": cy, "x": min(max(round(pos.x() * 100 / self.width() - cx / 2), 0), 100 - cx),
                 "y": min(max(round(pos.y() * 100 / self.height() - cy / 2), 0), 100 - cy)}]
            self.chosen = ("desk", len(self.layout_["desk"]) - 1)
        else:
            return False
        self.done()
        return True

    def add(self, t):
        """Add without dragging: to the chosen bar (or the first one), or the middle of the desktop."""
        bars = self.layout_["bars"]
        if t in M.DESK_ONLY or not bars and t not in M.BAR_ONLY:
            return self.place(t, QPointF(self.width() / 2, self.height() / 2))
        if not bars:
            return False
        i = self.chosen[1] if self.chosen and self.chosen[0] in ("bar", "item") else 0
        j = self.chosen[2] + 1 if self.chosen and self.chosen[0] == "item" else len(bars[i]["items"])
        bars[i]["items"].insert(j, t)
        self.chosen = ("item", i, j)
        self.done()
        return True

    def done(self):
        self.remember()
        self.update()
        self.changed.emit()
        self.picked.emit()

    # ---- undo, copy, move
    def remember(self):
        if self.layout_ != self.was:
            self.past, self.future = self.past[-60:] + [self.was], []
            self.was = copy.deepcopy(self.layout_)

    def step(self, a, b):
        self.remember()
        if a:
            b.append(self.was)
            self.layout_ = a.pop()
            self.was = copy.deepcopy(self.layout_)
            self.chosen, self.more = None, set()
            self.update()
            self.changed.emit()
            self.picked.emit()

    def mine(self):
        """The numbers of what is picked on the desktop."""
        return sorted(self.more) if self.more else [self.chosen[1]] if self.chosen and self.chosen[0] == "desk" else []

    def copy(self):
        c = self.chosen
        self.copied = [copy.deepcopy(self.layout_["desk"][i]) for i in self.mine()] or (
            [copy.deepcopy(self.layout_["bars"][c[1]])] if c and c[0] == "bar" else [self.layout_["bars"][c[1]]["items"][c[2]]] if c else [])

    def paste(self):
        at = []
        for v in copy.deepcopy(self.copied):
            if isinstance(v, str):
                self.add(v)
            elif "items" in v:
                if len(self.layout_["bars"]) < 8:
                    self.layout_["bars"].append(v)
                    self.chosen, self.more = ("bar", len(self.layout_["bars"]) - 1), set()
            else:
                v.update(x=min(v["x"] + 3, 100 - v["cx"]), y=min(v["y"] + 4, 100 - v["cy"]))
                self.layout_["desk"] = (self.layout_["desk"] or []) + [v]
                at.append(len(self.layout_["desk"]) - 1)
        if at:
            self.chosen, self.more = ("desk", at[-1]), set(at) if len(at) > 1 else set()
        self.done()

    def nudge(self, dx, dy):
        for i in self.mine():
            d = self.layout_["desk"][i]
            d["x"], d["y"] = min(max(round(d["x"] + dx, 1), 0), 100 - d["cx"]), min(max(round(d["y"] + dy, 1), 0), 100 - d["cy"])
        self.done()

    def stops(self, key):
        """Where things on the desktop can snap to, in percent: the sides, the middle, the bars, and the others."""
        size, all_, k = ("cx" if key == "x" else "cy"), [0, 2, 50, 98, 100], 100 / (self.width() if key == "x" else self.height())
        for i, d in enumerate(self.layout_["desk"] or []):
            if i not in self.mine():
                all_ += [d[key], d[key] + d[size] / 2, d[key] + d[size]]
        for r, _places, side in self.scene().bars:
            if side == (key == "x"):
                a, b = (r.left(), r.right()) if key == "x" else (r.top(), r.bottom())
                all_ += [a * k, b * k]
        return all_

    def snap(self, key, v, parts, free):
        """The nearest stop for one of these parts of it: (how much it moves, where the line is)."""
        near = 7 * 100 / (self.width() if key == "x" else self.height())
        best = min(((abs(v + p - s), s - v - p, s) for s in self.stops(key) for p in parts), default=None)
        return (best[1], best[2]) if best and best[0] < near and not free else (0, None)

    def remove(self):
        c = self.chosen
        if self.more:
            self.layout_["desk"] = [d for i, d in enumerate(self.layout_["desk"]) if i not in self.more]
            self.chosen, self.more = None, set()
            return self.done()
        if not c:
            return
        if c[0] == "bar":
            del self.layout_["bars"][c[1]]
        elif c[0] == "item":
            del self.layout_["bars"][c[1]]["items"][c[2]]
        else:
            del self.layout_["desk"][c[1]]
        self.chosen = ("bar", c[1]) if c[0] == "item" else None
        self.done()

    def shift(self, by):
        """Move the chosen thing one place along its bar."""
        c = self.chosen
        if c and c[0] == "item":
            items, j = self.layout_["bars"][c[1]]["items"], c[2] + by
            if 0 <= j < len(items):
                items.insert(j, items.pop(c[2]))
                self.chosen = ("item", c[1], j)
                self.done()

    # ---- the mouse
    def handle(self, pos):
        """The corner or edge of the picked thing under the mouse, or None."""
        if not self.chosen or self.chosen[0] != "desk" or self.more:
            return None
        r = self.scene().desk[self.chosen[1]]
        return next((k for k in HANDLES if (pos - grip(r, *k)).manhattanLength() < 11), None)

    def mousePressEvent(self, e):
        pos, pull = e.position(), self.handle(e.position())
        there = self.chosen if pull else self.hit(pos)
        self.hold = None
        many = bool(there) and there[0] == "desk" and bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if many:
            self.more = set(self.mine()) ^ {there[1]}
            there = ("desk", max(self.more)) if self.more else None
            self.more = self.more if len(self.more) > 1 else set()
        elif not (there and there[0] == "desk" and there[1] in self.more):
            self.more = set()
        self.chosen = there
        if there:
            self.hold = {"from": pos, "pull": pull, "moved": False, "was": {i: dict(self.layout_["desk"][i]) for i in self.mine()}}
        if e.button() == Qt.MouseButton.RightButton:
            self.hold = None
            self.menu(e.globalPosition().toPoint())
        self.update()
        self.picked.emit()

    def menu(self, at):
        m = QMenu(self)
        if self.chosen:
            for icon, name, act in (("edit-copy", "Copy", self.copy), ("edit-duplicate", "Another one like this", lambda: (self.copy(), self.paste())), ("edit-delete", "Remove", self.remove)):
                m.addAction(QIcon.fromTheme(icon), T(name), act)
        if self.copied:
            m.addAction(QIcon.fromTheme("edit-paste"), T("Paste"), self.paste)
        m.addAction(QIcon.fromTheme("edit-undo"), T("Undo"), lambda: self.step(self.past, self.future)).setEnabled(bool(self.past))
        m.popup(at)

    def mouseMoveEvent(self, e):
        pos = e.position()
        if not self.hold:
            pull = self.handle(pos)
            self.setCursor({(0, 0): Qt.CursorShape.SizeFDiagCursor, (1, 1): Qt.CursorShape.SizeFDiagCursor, (1, 0): Qt.CursorShape.SizeBDiagCursor, (0, 1): Qt.CursorShape.SizeBDiagCursor,
                            (.5, 0): Qt.CursorShape.SizeVerCursor, (.5, 1): Qt.CursorShape.SizeVerCursor}.get(pull, Qt.CursorShape.SizeHorCursor) if pull else
                           Qt.CursorShape.OpenHandCursor if self.hit(pos) else Qt.CursorShape.ArrowCursor)
            return
        if not self.hold["moved"] and (pos - self.hold["from"]).manhattanLength() < 4:
            return
        self.hold["moved"], self.lines = True, []
        c, move, free = self.chosen, pos - self.hold["from"], bool(e.modifiers() & Qt.KeyboardModifier.AltModifier)
        if c[0] == "desk":
            by = {"x": move.x() * 100 / self.width(), "y": move.y() * 100 / self.height()}
            if self.hold["pull"]:
                d, was = self.layout_["desk"][c[1]], self.hold["was"][c[1]]
                for key, size, part in (("x", "cx", self.hold["pull"][0]), ("y", "cy", self.hold["pull"][1])):
                    if part == .5:
                        continue
                    edge = was[key] + was[size] * part + by[key]
                    more, line = self.snap(key, edge, (0,), free)
                    edge += more
                    low, high = (min(max(edge, 0), was[key] + was[size] - 4), was[key] + was[size]) if part == 0 else (was[key], max(min(edge, 100), was[key] + 4))
                    d[key], d[size] = round(low, 1), round(high - low, 1)
                    self.lines += [(key, line)] if line is not None else []
            else:
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                first = self.hold["was"][c[1]]
                if e.modifiers() & Qt.KeyboardModifier.ShiftModifier:      # straight up or sideways
                    by["y" if abs(by["x"]) > abs(by["y"]) else "x"] = 0
                for key, size in (("x", "cx"), ("y", "cy")):
                    more, line = self.snap(key, first[key] + by[key], (0, first[size] / 2, first[size]), free)
                    self.lines += [(key, line)] if line is not None else []
                    for i, was in self.hold["was"].items():
                        self.layout_["desk"][i][key] = round(min(max(was[key] + by[key] + more, 0), 100 - was[size]), 1)
        else:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.target = pos
        self.update()

    def mouseReleaseEvent(self, e):
        hold, self.hold, self.target, self.lines = self.hold, None, None, []
        self.setCursor(Qt.CursorShape.ArrowCursor)
        if not hold or not hold["moved"]:
            return self.update()
        pos, c = e.position(), self.chosen
        if c[0] == "bar":
            self.layout_["bars"][c[1]]["edge"] = self.edge(pos)
        elif c[0] == "item":
            here, t = self.slot(pos), self.layout_["bars"][c[1]]["items"][c[2]]
            if here:
                i, j = here
                del self.layout_["bars"][c[1]]["items"][c[2]]
                j -= i == c[1] and j > c[2]
                self.layout_["bars"][i]["items"].insert(j, t)
                self.chosen = ("item", i, j)
            elif not self.rect().contains(pos.toPoint()):      # dragged off the screen: gone
                return self.remove()
            elif t not in M.BAR_ONLY:
                del self.layout_["bars"][c[1]]["items"][c[2]]
                self.place(t, pos)
                return
        self.done()

    def keyPressEvent(self, e):
        k, ctrl, up = e.key(), e.modifiers() & Qt.KeyboardModifier.ControlModifier, e.modifiers() & Qt.KeyboardModifier.ShiftModifier
        by, K_ = 5 if up else .5, Qt.Key
        way = {K_.Key_Left: (-by, 0), K_.Key_Right: (by, 0), K_.Key_Up: (0, -by), K_.Key_Down: (0, by)}.get(k)
        if k in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.remove()
        elif ctrl and k in (K_.Key_Z, K_.Key_Y):
            self.step(*((self.future, self.past) if up or k == K_.Key_Y else (self.past, self.future)))
        elif ctrl and k in (K_.Key_C, K_.Key_X, K_.Key_D):
            self.copy()
            self.remove() if k == K_.Key_X else self.paste() if k == K_.Key_D else None
        elif ctrl and k == K_.Key_V:
            self.paste()
        elif ctrl and k == K_.Key_A:
            self.more = set(range(len(self.layout_["desk"] or [])))
            self.chosen = ("desk", len(self.more) - 1) if self.more else None
            self.update()
            self.picked.emit()
        elif way and self.mine():
            self.nudge(*way)
        elif k in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            self.shift(-1)
        elif k in (Qt.Key.Key_Right, Qt.Key.Key_Down):
            self.shift(1)
        else:
            super().keyPressEvent(e)

    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(MIME):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        self.target = e.position()
        self.update()
        e.acceptProposedAction()

    def dragLeaveEvent(self, _e):
        self.target = None
        self.update()

    def dropEvent(self, e):
        self.target = None
        t = M.widget(bytes(e.mimeData().data(MIME)).decode(errors="replace"))
        if t and self.place(t, e.position()):
            e.acceptProposedAction()
        self.update()

    def behind(self):
        """Your own wallpaper, cut to the size of this picture."""
        f = L.wallpaper() or "/usr/share/wallpapers/Devium/contents/images/1920x1080.jpg"
        key = f"{f} {self.size()}"
        if key != self.wall_of:
            self.wall_of, reader = key, QImageReader(f)
            size, want = reader.size(), self.size() * self.devicePixelRatio()
            if size.isValid():
                reader.setScaledSize(size.scaled(want, Qt.AspectRatioMode.KeepAspectRatioByExpanding))
            pix = QPixmap.fromImage(reader.read())
            self.wall = None if pix.isNull() else pix.copy((pix.width() - want.width()) // 2, (pix.height() - want.height()) // 2, want.width(), want.height())
        return self.wall

    def paintEvent(self, _e):
        p = QPainter(self)
        s = paint(p, self.layout_, self.width(), self.height(), 24, self.chosen, True, self.behind(), self.more)
        p.setPen(QPen(QColor("#ff4fa3"), 1))
        for key, at in self.lines:
            x = at / 100 * (self.width() if key == "x" else self.height())
            p.drawLine(QPointF(x, 0), QPointF(x, self.height())) if key == "x" else p.drawLine(QPointF(0, x), QPointF(self.width(), x))
        if self.target is None:
            return
        p.setPen(QPen(QColor("#ffffff"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        c = self.chosen if self.hold else None
        if c and c[0] == "bar":
            w, h = self.width(), self.height()
            p.drawLine(*{"top": (4, 4, w - 4, 4), "bottom": (4, h - 4, w - 4, h - 4), "left": (4, 4, 4, h - 4), "right": (w - 4, 4, w - 4, h - 4)}[self.edge(self.target)])
        elif not c or c[0] == "item":
            here = self.slot(self.target)
            if here:
                r, places, side = s.bars[here[0]]
                at = (places[here[1]] if here[1] < len(places) else None)
                x = (at.top() if side else at.left()) if at else (places[-1].bottom() if side else places[-1].right()) if places else (r.center().y() if side else r.center().x())
                p.drawLine(QPointF(r.left() + 3, x), QPointF(r.right() - 3, x)) if side else p.drawLine(QPointF(x, r.top() + 3), QPointF(x, r.bottom() - 3))


class Shelf(QListWidget):
    """Everything that can go on the desktop. Drag it over, or double-click."""

    def __init__(self, known):
        super().__init__()
        self.setIconSize(QSize(22, 22))
        self.setDragEnabled(True)
        self.setFixedWidth(225)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAccessibleName(T("Things you can add"))
        extra = sorted((t for t in known if t not in M.ITEMS and not t.startswith("org.kde.plasma.private")), key=name_of)
        for t in [t for t in M.ITEMS if t in known] + extra:
            i = QListWidgetItem(icon_of(t), name_of(t))
            i.setData(Qt.ItemDataRole.UserRole, t)
            i.setToolTip(T(M.ITEMS[t][2]) if t in M.ITEMS else t)
            self.addItem(i)

    def startDrag(self, _actions):
        i = self.currentItem()
        if not i:
            return
        data = QMimeData()
        data.setData(MIME, i.data(Qt.ItemDataRole.UserRole).encode())
        d = QDrag(self)
        d.setMimeData(data)
        d.setPixmap(i.icon().pixmap(32, 32))
        d.exec(Qt.DropAction.CopyAction)

    def search(self, text):
        for n in range(self.count()):
            i = self.item(n)
            i.setHidden(text.strip().lower() not in (i.text() + " " + i.toolTip()).lower())


class LayoutMaker(S.Dialog):
    def __init__(self, page):
        super().__init__(page, "Layout maker", "Build your own desktop. Start from a layout below or from what you have now, then drag things around: "
                         "from the list onto a bar or the desktop, along a bar, or a whole bar to another side. Things snap to each other: hold Alt to stop that. "
                         "Ctrl+Z, Ctrl+C, Ctrl+V and the arrow keys work too. Nothing changes until you press "
                         "Use this layout.", 1240)
        have, known = M.now()
        self.now_ = have or copy.deepcopy(M.PRESETS[0][2])
        self.now_["desk"] = self.now_["desk"] or []
        self.starts = QHBoxLayout()
        self.starts.setSpacing(8)
        holder = QWidget()
        holder.setLayout(self.starts)
        area = QScrollArea()
        area.setWidget(holder)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setFixedHeight(128)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.add(area)

        self.screen_ = Screen(copy.deepcopy(self.now_))
        self.screen_.picked.connect(self.show_choice)
        self.shelf = Shelf(known or list(M.ITEMS))
        self.shelf.itemDoubleClicked.connect(lambda _i: self.add_one())
        find = S.QLineEdit()
        find.setPlaceholderText(T("Search"))
        find.textChanged.connect(self.shelf.search)
        left = QVBoxLayout()
        left.addWidget(find)
        left.addWidget(self.shelf, 1)
        left.addWidget(X.button(T("Add"), self.add_one, icon="list-add"))
        middle = QVBoxLayout()
        middle.addWidget(self.screen_, 1)
        self.under = X.label("", "subtitle")
        middle.addWidget(self.under)
        both = QHBoxLayout()
        both.setSpacing(14)
        both.addLayout(left)
        both.addLayout(middle, 1)
        both.addWidget(self.settings())
        self.add(both)
        self.fill_starts()
        self.show_choice()
        if not have:
            self.note.setText(T("Plasma isn't answering, so this shows an example."))
        self.finish(X.button(T("Use this layout"), self.go, True), X.button(T("Undo"), self.undo, icon="edit-undo"),
                    X.button(T("Save as my own"), self.save), X.button(T("Back to before"), self.off))
        self.resize(self.width(), min(820, self.screen().availableGeometry().height() - 60))

    # ---- layouts to start from
    def fill_starts(self):
        while self.starts.count():
            self.starts.takeAt(0).widget().deleteLater()
        own = M.mine()
        for name, v, can_delete in [(T("What I have now"), self.now_, False)] + [(n, v, True) for n, v in own.items()] + \
                [(T(n), v, False) for _i, n, v in M.PRESETS]:
            b = QPushButton()
            b.setObjectName("tile2")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setAccessibleName(name)
            b.setFixedSize(130, 106)
            col = QVBoxLayout(b)
            col.setContentsMargins(8, 7, 8, 5)
            col.setSpacing(3)
            pic = QLabel()
            pic.setPixmap(thumbnail(v))
            text = QLabel(name)
            text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            for w in (pic, text):
                w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                col.addWidget(w)
            b.clicked.connect(lambda _c=False, v=v: self.start(v))
            if can_delete:
                b.setToolTip(T("Right-click to delete"))
                b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                b.customContextMenuRequested.connect(lambda _p, n=name: self.forget(n))
            self.starts.addWidget(b)

    def start(self, v):
        v = copy.deepcopy(v)
        if v["desk"] is None:      # this layout is about the bars: your widgets stay
            v["desk"] = copy.deepcopy(self.screen_.layout_["desk"])
        self.screen_.layout_, self.screen_.chosen, self.screen_.more = v, None, set()
        self.screen_.done()

    def forget(self, name):
        if QMessageBox.question(self, T("Layout maker"), T("Delete this layout?") + f"\n{name}") == QMessageBox.StandardButton.Yes:
            M.save_mine({k: v for k, v in M.mine().items() if k != name})
            self.fill_starts()

    # ---- the bar you clicked
    def settings(self):
        box = QWidget()
        box.setFixedWidth(270)
        col = QVBoxLayout(box)
        col.setContentsMargins(0, 0, 0, 0)
        self.bar_box = QWidget()
        g = S.QGridLayout(self.bar_box)
        g.setContentsMargins(0, 0, 0, 0)
        self.pick = {k: S.picker(o, "") for k, o in (("edge", M.EDGES), ("align", M.ALIGN), ("length", M.LENGTH), ("hide", M.HIDE), ("opacity", M.OPACITY))}
        self.size_, self.percent = S.QSpinBox(), S.QSpinBox()
        self.size_.setRange(20, 200)
        self.size_.setSuffix(" px")
        self.percent.setRange(10, 100)
        self.percent.setSuffix(" %")
        self.floating = QCheckBox(T("Floating, with round corners"))
        for n, (name, w) in enumerate((("Side", self.pick["edge"]), ("Position", self.pick["align"]), ("Length", self.pick["length"]), ("How long", self.percent),
                                       ("Thickness", self.size_), ("Hiding", self.pick["hide"]), ("Background", self.pick["opacity"]))):
            g.addWidget(QLabel(T(name)), n, 0)
            g.addWidget(w, n, 1)
            if isinstance(w, QComboBox):      # long choices don't make the window wider
                w.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                w.setMinimumContentsLength(8)
            w.setAccessibleName(T(name))
            w.currentIndexChanged.connect(self.read_bar) if isinstance(w, QComboBox) else w.valueChanged.connect(self.read_bar)
        g.addWidget(self.floating, 7, 0, 1, 2)
        g.setColumnStretch(1, 1)
        self.floating.toggled.connect(self.read_bar)
        col.addWidget(self.bar_box)
        self.back, self.forth = X.button(T("Move back"), lambda: self.screen_.shift(-1)), X.button(T("Move forward"), lambda: self.screen_.shift(1))
        self.gone = X.button(T("Remove"), self.screen_.remove, icon="edit-delete")
        col.addStretch(1)
        col.addLayout(X.row(self.back, self.forth))
        col.addLayout(X.row(self.gone, X.button(T("Add a bar"), self.add_bar, icon="list-add")))
        return box

    def show_choice(self):
        c, v = self.screen_.chosen, self.screen_.layout_
        on_bar = bool(c) and c[0] in ("bar", "item")
        self.bar_box.setEnabled(on_bar)
        self.gone.setEnabled(bool(c))
        self.back.setEnabled(bool(c) and c[0] == "item" and c[2] > 0)
        self.forth.setEnabled(bool(c) and c[0] == "item" and c[2] < len(v["bars"][c[1]]["items"]) - 1)
        if not c:
            self.under.setText(T("Click a bar or something on it to change it.") if v["bars"] else
                               T("No bars: Meta+Space still opens search, and a right-click on the desktop still works."))
        elif c[0] == "bar":
            self.under.setText(T("This bar:"))
        else:
            t = v["bars"][c[1]]["items"][c[2]] if c[0] == "item" else v["desk"][c[1]]["w"]
            self.under.setText(name_of(t) + (": " + T(M.ITEMS[t][2]) if t in M.ITEMS else "") + (". " + T("Drag its corners to change the size.") if c[0] == "desk" else ""))
        if on_bar:
            b = v["bars"][c[1]]
            fields = [*self.pick.values(), self.size_, self.percent, self.floating]
            for w in fields:
                w.blockSignals(True)
            for k, w in self.pick.items():
                w.setCurrentIndex(w.findData(b[k]))
            self.size_.setValue(b["size"])
            self.percent.setValue(b["percent"])
            self.floating.setChecked(b["float"])
            for w in fields:
                w.blockSignals(False)
            self.percent.setEnabled(b["length"] == "custom")

    def read_bar(self, *_a):
        c = self.screen_.chosen
        if c and c[0] in ("bar", "item"):
            b = self.screen_.layout_["bars"][c[1]]
            b.update({k: w.currentData() for k, w in self.pick.items()}, size=self.size_.value(), percent=self.percent.value())
            b["float"] = self.floating.isChecked()
            self.percent.setEnabled(b["length"] == "custom")
            self.screen_.remember()
            self.screen_.update()

    def add_bar(self):
        bars = self.screen_.layout_["bars"]
        if len(bars) >= 8:
            return
        used = [b["edge"] for b in bars]
        bars.append(M.bar(next((e for e in M.EDGES if e not in used), "top"), []))
        self.screen_.chosen = ("bar", len(bars) - 1)
        self.screen_.done()

    def add_one(self):
        i = self.shelf.currentItem()
        if i and not self.screen_.add(i.data(Qt.ItemDataRole.UserRole)):
            self.under.setText(T("This only works on a bar. Press Add a bar first."))

    # ---- the buttons
    def reload(self, ok):
        if ok:
            have, _known = M.now()
            if have:
                self.now_ = have
                self.fill_starts()

    def go(self):
        self.use("layout", self.screen_.layout_, "Done! Not what you wanted? Press Undo.", self.reload)

    def after_undo(self, ok):
        self.reload(ok)
        self.start(self.now_)

    def undo(self):
        self.work([S.STUDIO, "undo"], "Took back the last change.", self.after_undo)

    def off(self):
        self.use("layout", None, "The desktop you had before your first layout.", self.after_undo)

    def save(self):
        name, ok = QInputDialog.getText(self, T("Layout maker"), T("A name for your layout:"))
        if ok and name.strip():
            M.save_mine({**M.mine(), name.strip()[:40]: M.clean(json.loads(json.dumps(self.screen_.layout_)))})
            self.fill_starts()
            self.note.setText(T("Saved. It's in the row at the top."))
