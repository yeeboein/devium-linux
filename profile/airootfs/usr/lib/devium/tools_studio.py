"""Devium Tools > Make it yours: every way to change how Devium looks, one tile each, all off until you use it.

The work is done by look_studio.py in its own process, so this window never freezes and every change can be undone.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile

from PyQt6.QtCore import QByteArray, QPointF, QProcess, QProcessEnvironment, QRectF, QSize, Qt, QTime, QTimer
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QIcon, QLinearGradient, QPainter, QPen, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
                             QSlider, QSpinBox, QTimeEdit, QVBoxLayout, QWidget)

import auto_icons
import devium_icons
import devium_ui as ui
import grub_theme
import lock_screen
import look_fonts
import look_pointer
import look_sounds
import look_studio as L
import look_terminal
import look_windows
import tools_extra as X
from devium_i18n import T
from wrap import Columns

STUDIO = os.path.join(L.LIB, "look_studio.py")
ICONS = os.path.join(L.LIB, "devium_icons.py")
PICTURES = " (*.png *.jpg *.jpeg *.webp *.svg)"
PHOTOS = " (*.png *.jpg *.jpeg *.webp *.bmp)"


# ----------------------------------------------------------------- small pieces
def svg_pixmap(svg, w, h):
    ratio = 2
    pix = QPixmap(w * ratio, h * ratio)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(0, 0, w * ratio, h * ratio))
    p.end()
    pix.setDevicePixelRatio(ratio)
    return pix


def picker(options, now):
    """A drop-down from {key: name}."""
    box = QComboBox()
    for k, name in options.items():
        box.addItem(T(name), k)
    box.setCurrentIndex(max(0, box.findData(now)))
    return box


def slider(low, high, now, unit=""):
    """A slider with its number next to it. Returns (the slider, a row with both)."""
    s, n = QSlider(Qt.Orientation.Horizontal), QLabel()
    s.setRange(low, high)
    s.setMinimumWidth(140)
    n.setMinimumWidth(48)
    s.valueChanged.connect(lambda v: n.setText(f"{v}{unit}"))
    s.setValue(now)
    n.setText(f"{now}{unit}")
    holder = QWidget()
    r = QHBoxLayout(holder)
    r.setContentsMargins(0, 0, 0, 0)
    r.addWidget(s)
    r.addWidget(n)
    return s, holder


class ColourButton(QPushButton):
    """A button that shows a colour and lets you pick another."""

    def __init__(self, value, changed, name=""):
        super().__init__(name)
        self.changed = changed
        self.setMinimumHeight(38)
        self.set(value)
        self.clicked.connect(self.ask)

    def set(self, value):
        self.value = value
        self.setIcon(X.swatch(value, value, 26, ring=True))
        self.setIconSize(QSize(24, 24))
        self.setToolTip(value)

    def ask(self):
        c = QColorDialog.getColor(QColor(self.value), self, T("Pick any colour"))
        if c.isValid():
            self.set(c.name())
            self.changed()


def problem_of(text):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


class Dialog(QDialog):
    """One feature: a title, a few words, the choices, and buttons that work in the background."""

    def __init__(self, page, title, intro, width=560):
        super().__init__(page)
        self.page = page
        self.setWindowTitle(T(title))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        area = QScrollArea()      # small laptop screens: the choices scroll, the buttons stay
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        self.col = QVBoxLayout(inner)
        self.col.setContentsMargins(22, 18, 22, 8)
        self.col.setSpacing(10)
        self.col.addWidget(X.label(T(title), "title"))
        self.col.addWidget(X.label(T(intro), "subtitle"))
        area.setWidget(inner)
        outer.addWidget(area, 1)
        self.area = area
        self.foot = QVBoxLayout()
        self.foot.setContentsMargins(22, 4, 22, 16)
        outer.addLayout(self.foot)
        self.note = X.label("", "subtitle")
        self.foot.addWidget(self.note)
        self.wide, self.proc, self.buttons = width, None, []

    def add(self, *things):
        for w in things:
            self.col.addLayout(w) if isinstance(w, QHBoxLayout) else self.col.addWidget(w)
        return things[0]

    def fields(self, *pairs):
        """Rows of "name: choice"."""
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setColumnStretch(1, 1)
        for i, (name, field) in enumerate(pairs):
            text = QLabel(T(name))
            text.setWordWrap(True)
            text.setMinimumWidth(90)
            g.addWidget(text, i, 0)
            g.addWidget(field, i, 1)
        return self.add(w)

    def finish(self, *buttons):
        self.buttons = list(buttons)
        close = X.button(T("Close"), self.accept)
        r = X.row(*buttons)
        r.addWidget(close)
        self.foot.addLayout(r)
        self.col.addStretch(1)
        room = self.screen().availableGeometry()
        want = self.area.widget().sizeHint().height() + self.foot.sizeHint().height() + 40
        self.resize(min(self.wide, room.width() - 40), min(max(want, 260), room.height() - 60))
        return self

    def work(self, args, done=T("Done!"), after=None, program="python3"):
        """Run a command without freezing. done: what to say when it worked."""
        if self.proc is not None:
            return
        self.note.setText(T("Working…"))
        for b in self.buttons:
            b.setEnabled(False)
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)

        def finished(code, _status=None):
            text = bytes(self.proc.readAll()).decode(errors="replace")
            self.proc = None
            for b in self.buttons:
                b.setEnabled(True)
            self.note.setText(T(done) if code == 0 else T(problem_of(text) or "That didn't work."))
            self.page.show_state()
            if after:
                after(code == 0)

        self.proc.finished.connect(finished)
        self.proc.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and self.proc and finished(1))
        self.proc.start(program, args)

    def closeEvent(self, e):
        self.reject()
        e.ignore()

    def reject(self):
        if self.proc is None:      # let a change finish first
            super().reject()

    def accept(self):
        if self.proc is None:
            super().accept()

    def use(self, key, value, done="Done!", after=None):
        """Use one part of the look (None: back to normal)."""
        self.work([STUDIO, "set", key, json.dumps(value)], done, after)


# ----------------------------------------------------------------- colours
LOGIN_THEME = "/usr/share/sddm/themes/devium"


class Accent(Dialog):
    def __init__(self, page):
        super().__init__(page, "Your own two-tone accent", "Pick both colours yourself. Icons, buttons and every Devium app go from the "
                                                           "first colour to the second.")
        a, b = L.accent()
        self.a, self.b = ColourButton(a, self.show_it, T("First colour")), ColourButton(b, self.show_it, T("Second colour"))
        self.pic = QLabel()
        self.pic.setFixedHeight(76)
        self.add(self.pic, X.row(self.a, self.b, X.button(T("Swap"), self.swap), X.button(T("Pick a partner for me"), self.partner)))
        self.login = QCheckBox(T("Use it on the login screen too (asks for your password)"))
        self.login.setVisible(os.path.isdir(LOGIN_THEME))
        self.add(self.login)
        self.show_it()
        self.finish(X.button(T("Use these colours"), self.go, True, "dialog-ok"))

    def show_it(self):
        self.pic.setPixmap(gradient(self.a.value, self.b.value))

    def swap(self):
        a, b = self.a.value, self.b.value
        self.a.set(b)
        self.b.set(a)
        self.show_it()

    def partner(self):
        self.b.set(X.second_colour(self.a.value))
        self.show_it()

    def go(self):
        self.work([STUDIO, "accent", self.a.value, self.b.value] + (["login"] if self.login.isChecked() else []),
                  "Done! Devium apps use the new colours next time you open them.", lambda ok: ok and self.accept())


def gradient(a, b, w=500, h=76):
    """A wide bar from one colour to the other."""
    pix = QPixmap(w * 2, h * 2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    g = QLinearGradient(0, 0, w * 2, 0)
    g.setColorAt(0, QColor(a))
    g.setColorAt(1, QColor(b))
    p.setBrush(g)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(0, 0, w * 2, h * 2), min(36, h), min(36, h))
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


SHAPE_NAMES = {"rounded": "Rounded (normal)", "circle": "Circle", "squircle": "Squircle", "square": "Square", "none": "No background"}


class Shape(Dialog):
    def __init__(self, page):
        super().__init__(page, "Icon shape", "The shape behind every Devium icon: apps, folders, files and websites installed "
                                             "as apps.")
        self.list = QListWidget()
        self.list.setObjectName("plain")
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setIconSize(QSize(72, 72))
        self.list.setGridSize(QSize(126, 122))
        self.list.setMovement(QListWidget.Movement.Static)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setMinimumHeight(260)
        a, b = devium_icons.icon_colours()
        try:
            svg = open(os.path.join(devium_icons.SYS_ICONS, "Devium", "scalable", "places", "folder.svg")).read()
        except OSError:
            svg = ""
        now = L.part("shape") or "rounded"
        for key, name in SHAPE_NAMES.items():
            it = QListWidgetItem(QIcon(svg_pixmap(devium_icons.shaped(devium_icons.coloured(svg, a, b), key), 72, 72)), T(name))
            it.setData(Qt.ItemDataRole.UserRole, key)
            self.list.addItem(it)
            if key == now:
                self.list.setCurrentItem(it)
        self.list.itemActivated.connect(lambda _i: self.go())
        self.add(self.list)
        self.finish(X.button(T("Use this shape"), self.go, True, "dialog-ok"))

    def go(self):
        it = self.list.currentItem()
        key = it.data(Qt.ItemDataRole.UserRole) if it else "rounded"
        self.use("shape", None if key == "rounded" else key, "Done! Apps that are open show it after you restart them.")


class Folders(Dialog):
    def __init__(self, page):
        super().__init__(page, "Folder colours", "Give each kind of folder its own colour. Folders you don't change keep your "
                                                 "icon colour.")
        self.now = dict(L.part("folders") or {})
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        self.keys = {}
        for i, (key, name, _icon) in enumerate(devium_icons.FOLDERS):
            pick = QPushButton(T(name))
            pick.setMinimumHeight(38)
            pick.setIconSize(QSize(24, 24))
            pick.clicked.connect(lambda _c=False, k=key: self.pick(k))
            clear = X.button("", lambda _c=False, k=key: self.clear(k), icon="edit-undo")
            clear.setToolTip(T("Same as the other icons"))
            r, c = i // 2, i % 2 * 2
            g.addWidget(pick, r, c)
            g.addWidget(clear, r, c + 1)
            self.keys[key] = (pick, clear)
        self.add(w)
        self.show_all()
        if L.KDE:
            self.add(X.label(T("One single folder"), "h2"),
                     X.label(T("Or right-click a folder in the file manager and choose Folder colour."), "subtitle"),
                     X.row(X.button(T("Choose a folder…"), self.one, icon="folder"),
                           X.button(T("Put one back to normal…"), lambda: self.one(False), icon="edit-undo")))
        self.finish(X.button(T("Use these colours"), self.go, True, "dialog-ok"),
                    X.button(T("All back to normal"), self.reset, icon="edit-undo"))

    def show_all(self):
        for k, (pick, clear) in self.keys.items():
            c = self.now.get(k) or devium_icons.icon_colours()
            pick.setIcon(X.swatch(*c, 26))
            clear.setVisible(k in self.now)

    def pick(self, k):
        c = QColorDialog.getColor(QColor((self.now.get(k) or devium_icons.icon_colours())[0]), self, T("Pick any colour"))
        if c.isValid():
            self.now[k] = [c.name(), X.second_colour(c.name())]
            self.show_all()

    def clear(self, k):
        self.now.pop(k, None)
        self.show_all()

    def go(self):
        self.use("folders", self.now or None)

    def reset(self):
        self.now = {}
        self.show_all()
        self.go()

    def one(self, colour=True):
        path = QFileDialog.getExistingDirectory(self, T("Choose a folder"), L.HOME)
        if not path:
            return
        value = "normal"
        if colour is not False:
            c = QColorDialog.getColor(QColor(L.accent()[0]), self, T("Pick any colour"))
            if not c.isValid():
                return
            value = c.name()
        self.work([ICONS, "folder", value, path], "Done! Press F5 in the file manager if you don't see it yet.")


# ----------------------------------------------------------------- app icons
class Apps(Dialog):
    def __init__(self, page):
        super().__init__(page, "App icons", "New apps get a Devium icon by themselves: the background of their logo is taken away "
                                            "and the logo goes on the Devium tile, all on this computer. You can also give any app "
                                            "your own picture or an emoji.", 680)
        self.auto = QCheckBox(T("Give new apps a Devium icon by themselves"))
        self.auto.setChecked(auto_icons.settings()["on"])
        self.auto.clicked.connect(self.switch)
        self.search = QLineEdit()
        self.search.setPlaceholderText(T("Search your apps"))
        self.search.textChanged.connect(self.filter)
        self.list = QListWidget()
        self.list.setObjectName("plain")
        self.list.setIconSize(QSize(32, 32))
        self.list.setMinimumHeight(270)
        self.list.currentItemChanged.connect(lambda *_a: self.show_app())
        self.tile = QCheckBox(T("On a tile in my icon colours"))
        self.dev = X.button(T("Give it a Devium icon"), self.devium, icon="devium")
        self.own = X.button(T("Leave this app alone"), self.leave)
        self.every = X.button(T("All my apps"), self.all_apps)
        self.every.setToolTip(T("Give every app a Devium icon, not only new ones"))
        self.add(self.auto, self.search, self.list, X.row(self.dev, self.own, self.every), self.tile)
        self.pic, self.emo = X.button(T("Choose a picture…"), self.picture, True, "document-open"), X.button(T("Use an emoji…"), self.emoji)
        self.back = X.button(T("Back to normal"), self.normal, icon="edit-undo")
        self.fill()
        self.tile.clicked.connect(self.tile_changed)
        self.finish(self.pic, self.emo, self.back)
        self.buttons += [self.auto, self.dev, self.own, self.every]

    def refresh(self, app=None):
        self.work([ICONS, "apps"], "Done! The dock shows it after a moment.", lambda _ok: self.fill(app))

    def switch(self, on):
        auto_icons.switch(on)
        self.refresh(self.app())

    def devium(self):
        app = self.app()
        if not app:
            return self.save({})
        icon = auto_icons.every_app().get(app)
        if icon and auto_icons.has_devium_icon(icon):
            self.note.setText(T("This app has a Devium icon already."))
        elif not icon or not auto_icons.picture_of(icon):
            self.note.setText(T("No picture was found for this app. Choose one yourself below."))
        else:
            auto_icons.switch(True)
            auto_icons.give(app)
            self.auto.setChecked(True)
            self.save(None)      # instead of your own picture

    def leave(self):
        if not self.app():
            return self.save({})
        auto_icons.leave(self.app())
        self.refresh(self.app())

    def all_apps(self):
        auto_icons.switch(True)
        self.auto.setChecked(True)
        auto_icons.update(everything=True)
        self.refresh(self.app())

    def fill(self, keep=None):
        self.list.clear()
        auto = auto_icons.settings()
        mine, seen = devium_icons.app_choices(), {}
        for d in [devium_icons.USER_APPS] + devium_icons.app_dirs():
            for path in sorted(glob.glob(os.path.join(d, "*.desktop"))):
                app = os.path.basename(path)
                if app in seen or not re.fullmatch(r"[\w.+@ -]+\.desktop", app):
                    continue
                head = devium_icons.read_text(path).split("\n[")[0]
                seen[app] = None
                if re.search(r"^(NoDisplay|Hidden)\s*=\s*true", head, re.M | re.I) or "\nType=Application" not in "\n" + head:
                    continue
                name, icon = re.search(r"^Name=(.*)$", head, re.M), re.search(r"^Icon=(.*)$", head, re.M)
                seen[app] = (name[1] if name else app, icon[1] if icon else "")
        for app, info in sorted(seen.items(), key=lambda x: (x[0] not in mine, (x[1] or [""])[0].lower())):
            if not info:
                continue
            icon = QIcon(info[1]) if info[1].startswith("/") else QIcon.fromTheme(info[1], QIcon.fromTheme("application-x-executable"))
            it = QListWidgetItem(icon, info[0] + ("   (" + T("your icon") + ")" if app in mine else
                                                 "   (" + T("left alone") + ")" if app in auto["skip"] else
                                                 "   (" + T("Devium icon") + ")" if auto["on"] and app in auto["apps"] else ""))
            it.setData(Qt.ItemDataRole.UserRole, app)
            self.list.addItem(it)
            if app == keep:
                self.list.setCurrentItem(it)
        self.filter(self.search.text())
        self.show_app()

    def filter(self, text):
        for i in range(self.list.count()):
            self.list.item(i).setHidden(text.strip().lower() not in self.list.item(i).text().lower())

    def app(self):
        it = self.list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it and not it.isHidden() else None

    def show_app(self):
        c = devium_icons.app_choices().get(self.app() or "")
        self.back.setEnabled(bool(c))
        self.tile.setChecked(bool(c and c.get("tile")))
        self.tile.setVisible(bool(c))

    def save(self, change):
        app = self.app()
        if not app:
            self.note.setText(T("Pick an app in the list first."))
            return
        c = devium_icons.app_choices()
        if change is None:
            c.pop(app, None)
        else:
            c[app] = {**change, "tile": self.tile.isChecked()}
        L.store(devium_icons.APP_ICONS, c)
        self.refresh(app)

    def picture(self):
        if not self.app():
            return self.save({})
        f, _x = QFileDialog.getOpenFileName(self, T("Choose a picture"), L.HOME, T("Pictures") + PICTURES)
        if f:      # our own copy, so it still works when the picture moves
            os.makedirs(devium_icons.APP_ART, exist_ok=True)
            mine = os.path.join(devium_icons.APP_ART, "own-" + self.app()[:-8] + os.path.splitext(f)[1].lower())
            if os.path.abspath(f) != mine:
                shutil.copyfile(f, mine)
            self.save({"picture": mine})

    def emoji(self):
        if not self.app():
            return self.save({})
        d = QDialog(self)
        d.setWindowTitle(T("Use an emoji"))
        v = QVBoxLayout(d)
        line = QLineEdit()
        line.setMaxLength(12)
        line.setPlaceholderText(T("Type or paste one emoji"))
        v.addWidget(line)
        g = QGridLayout()
        for i, e in enumerate("🦊 🐧 🐱 🐶 🐼 🦄 🐸 🦖 🌍 🌙 ⭐ 🔥 🌈 ❄️ 🌸 🍀 🍕 🍩 ☕ 🎮 🎧 🎵 🎬 📷 📚 ✏️ 💼 💻 🛒 💬 📁 🚀".split()):
            b = QPushButton(e)
            b.setFixedSize(46, 42)
            b.setStyleSheet("font-size: 17pt; padding: 0;")
            b.clicked.connect(lambda _c=False, e=e: (line.setText(e), d.accept()))
            g.addWidget(b, i // 8, i % 8)
        v.addLayout(g)
        v.addLayout(X.row(X.button(T("Use it"), d.accept, True), X.button(T("Cancel"), d.reject)))
        if d.exec() and line.text().strip():
            self.save({"emoji": line.text().strip()})

    def tile_changed(self):
        c = devium_icons.app_choices().get(self.app() or "")
        if c:
            self.save({k: v for k, v in c.items() if k != "tile"})

    def normal(self):
        self.save(None)


# ----------------------------------------------------------------- windows, pointer
class Windows(Dialog):
    def __init__(self, page):
        hypr = L.HYPR
        super().__init__(page, "Window corners" if hypr else "Window buttons and corners",
                         "How round the corners of your windows are." if hypr else
                         "Make your own close, minimise and maximise buttons, and round the corners at the top of your windows.")
        s = {**look_windows.START, **(L.part("windows") or {})}
        self.pic = QLabel()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.add(self.pic)
        self.box = {k: picker(o, s[k]) for k, o in (("shape", look_windows.SHAPES), ("colours", look_windows.COLOURS),
                                                    ("symbols", look_windows.SYMBOLS), ("side", look_windows.SIDES),
                                                    ("order", look_windows.ORDERS))}
        self.size_box, size = slider(10, 24, s["size"], " px")
        self.radius, radius = slider(0, 24, s["radius"], " px")
        if hypr:
            self.fields(("Roundness:", radius))
        else:
            self.fields(("Shape:", self.box["shape"]), ("Colours:", self.box["colours"]), ("Symbols:", self.box["symbols"]),
                        ("Side:", self.box["side"]), ("Order:", self.box["order"]), ("Size:", size), ("Corners:", radius))
        for b in self.box.values():
            b.currentIndexChanged.connect(lambda _i: self.show_it())
        for x in (self.size_box, self.radius):
            x.valueChanged.connect(lambda _v: self.show_it())
        if L.KDE:
            self.add(X.label(T("The corners at the bottom stay square: KDE's own window themes can't round them. Apps that draw "
                               "their own title bar, like Firefox and Chrome, keep theirs."), "subtitle"))
        self.show_it()
        self.finish(X.button(T("Use this"), self.go, True, "dialog-ok"),
                    X.button(T("Back to normal"), lambda: self.use("windows", None), icon="edit-undo"))

    def value(self):
        return look_windows.clean({**{k: b.currentData() for k, b in self.box.items()}, "size": self.size_box.value(),
                                   "radius": self.radius.value()})

    def show_it(self):
        self.pic.setPixmap(svg_pixmap(look_windows.preview_svg(self.value()), 360, 130))

    def go(self):
        if not look_windows.ready():
            self.note.setText(T("Installing KDE's part for custom title bars first…"))
            X.root(self, T("Custom title bars"), "install", "aurorae")
            if not look_windows.ready():
                self.note.setText(T("That part could not be installed, so your title bars stay as they are."))
                return
        self.use("windows", self.value(), "Done! If anything looks wrong, press Back to normal.")


class Pointer(Dialog):
    def __init__(self, page):
        super().__init__(page, "Pointer", "A mouse pointer in your own colour, drawn by Devium.")
        s = L.part("pointer") or look_pointer.START
        self.pic = QLabel()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.add(self.pic)
        self.shape, self.colour = picker(look_pointer.SHAPES, s["shape"]), picker(look_pointer.COLOURS, s["colour"])
        self.size_box = QComboBox()
        for n, name in look_pointer.SIZES.items():
            self.size_box.addItem(T(name), n)
        self.size_box.setCurrentIndex(max(0, self.size_box.findData(s["size"])))
        self.fields(("Shape:", self.shape), ("Colour:", self.colour), ("Size:", self.size_box))
        for b in (self.shape, self.colour, self.size_box):
            b.currentIndexChanged.connect(lambda _i: self.show_it())
        self.show_it()
        self.finish(X.button(T("Use this pointer"), lambda: self.use(
            "pointer", self.value(), "Done! Apps that are open may keep the old pointer until you restart them."), True, "dialog-ok"),
            X.button(T("Back to normal"), lambda: self.use("pointer", None), icon="edit-undo"))

    def value(self):
        return {"shape": self.shape.currentData(), "colour": self.colour.currentData(), "size": self.size_box.currentData()}

    def show_it(self):
        v = self.value()
        all_, ink = look_pointer.shapes(v), look_pointer.ink(v)
        n = min(v["size"], 48)
        pix = QPixmap(920, 160)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for x, c in ((0, "#f3f5f8"), (460, "#242a32")):      # how it looks on light and on dark
            p.fillRect(x, 0, 460, 160, QColor(c))
            for i, name in enumerate(("arrow", "hand", "text", "progress")):
                p.drawImage(x + 34 + i * 106, 80 - n, look_pointer.draw(name, all_[name][0], n * 2, ink, .3))
        p.end()
        pix.setDevicePixelRatio(2)
        self.pic.setPixmap(pix)


# ----------------------------------------------------------------- fonts, terminal
class Fonts(Dialog):
    def __init__(self, page):
        super().__init__(page, "Fonts", "The font of your menus, windows and apps, and the one for code.")
        s = {**look_fonts.START, **(L.part("fonts") or {})}
        self.ui, self.mono, self.size_box = QComboBox(), QComboBox(), QSpinBox()
        self.size_box.setRange(7, 18)
        self.size_box.setValue(s["size"])
        for box in (self.ui, self.mono):
            box.currentIndexChanged.connect(lambda _i: self.show_it())
        self.size_box.valueChanged.connect(lambda _v: self.show_it())
        self.fields(("Everything:", self.ui), ("Code and terminal:", self.mono), ("Size:", self.size_box))
        self.sample, self.code = QLabel(T("The quick brown fox jumps over the lazy dog") + "  123"), QLabel("def hello():  # 0O 1lI {}")
        for l in (self.sample, self.code):
            l.setWordWrap(True)
            l.setMinimumHeight(44)
        self.add(self.sample, self.code)
        self.fill(s["ui"], s["mono"])
        more = [f for f in look_fonts.MORE if f[1] not in self.have]
        if more and shutil.which("pacman"):
            self.more = QComboBox()
            for pkg, name in more:
                self.more.addItem(name, pkg)
            self.add(X.label(T("Get another font"), "h2"),
                     X.row(self.more, X.button(T("Install…"), self.get, icon="download"),
                           X.label(T("or double-click any .ttf file you have"), "subtitle", wrap=False)))
        self.finish(X.button(T("Use these fonts"), self.go, True, "dialog-ok"),
                    X.button(T("Back to normal"), lambda: self.use("fonts", None), icon="edit-undo"))

    def fill(self, a, b):
        self.have = set(QFontDatabase.families())
        for box, now, keep in ((self.ui, a, lambda f: not QFontDatabase.isFixedPitch(f)), (self.mono, b, QFontDatabase.isFixedPitch)):
            box.clear()
            box.addItem(T("Devium's normal font"), "")
            for f in sorted(self.have, key=str.lower):
                if keep(f) and not QFontDatabase.isPrivateFamily(f) and L.NAME.fullmatch(f) and "Emoji" not in f:
                    box.addItem(f, f)
            box.setCurrentIndex(max(0, box.findData(now)))

    def show_it(self):
        # a style sheet, because the app's own one sets the size and would win over setFont
        for l, f, plain in ((self.sample, self.ui.currentData(), "Noto Sans"), (self.code, self.mono.currentData(), "JetBrains Mono")):
            l.setStyleSheet(f"font-family: '{f or plain}'; font-size: {self.size_box.value() + 4}pt;")

    def get(self):
        X.root(self, T("Install a font"), "install", self.more.currentData())
        name = self.more.currentText()
        QFontDatabase.removeAllApplicationFonts()
        if name in look_fonts.families():
            self.note.setText(T("Installed. Close Devium Tools and open it again to see the font in the list."))

    def go(self):
        a, b, n = self.ui.currentData(), self.mono.currentData(), self.size_box.value()
        self.use("fonts", {"ui": a, "mono": b, "size": n} if a or b or n != 10 else None,
                 "Done! Apps that are open use it after you restart them.")


def terminal_picture(key, w=236, h=104):
    t = look_terminal.colours(key)
    pix = QPixmap(w * 2, h * 2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(2, 2)
    p.setPen(QPen(QColor(128, 128, 128, 90), 1))
    p.setBrush(QColor(t["bg"]))
    p.drawRoundedRect(QRectF(.5, .5, w - 1, h - 1), 10, 10)
    f = QFont("JetBrains Mono")
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setPixelSize(12)
    p.setFont(f)
    c = t["c"]
    for y, bits in ((24, (("~/code ", c[4]), ("❯ ", c[5]), ("git status", t["fg"]))),
                    (42, (("modified ", c[3]), ("look.py", t["fg"]))), (60, (("passed ", c[2]), ("12  ", t["fg"]), ("failed ", c[1]), ("0", t["fg"])))):
        x = 12
        for text, col in bits:
            p.setPen(QColor(col))
            p.drawText(QPointF(x, y), text)
            x += p.fontMetrics().horizontalAdvance(text)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(8):
        p.setBrush(QColor(c[i]))
        p.drawEllipse(QPointF(18 + i * 18, h - 17), 6, 6)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


class Terminal(Dialog):
    def __init__(self, page):
        super().__init__(page, "Terminal colours", "Colours for the terminal: a well-known theme, or one that follows your "
                                                   "accent colour.", 830)
        self.list = QListWidget()
        self.list.setObjectName("plain")
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setIconSize(QSize(236, 104))
        self.list.setGridSize(QSize(252, 142))
        self.list.setMovement(QListWidget.Movement.Static)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setMinimumHeight(440)
        now = L.part("terminal")
        for key, name in look_terminal.THEMES.items():
            it = QListWidgetItem(QIcon(terminal_picture(key)), T(name))
            it.setData(Qt.ItemDataRole.UserRole, key)
            self.list.addItem(it)
            if key == now:
                self.list.setCurrentItem(it)
        self.list.itemActivated.connect(lambda _i: self.go())
        self.add(self.list)
        self.finish(X.button(T("Use these colours"), self.go, True, "dialog-ok"),
                    X.button(T("Back to normal"), lambda: self.use("terminal", None), icon="edit-undo"))

    def go(self):
        it = self.list.currentItem()
        if not it:
            self.note.setText(T("Pick one first."))
            return
        self.use("terminal", it.data(Qt.ItemDataRole.UserRole), "Done! Open a new terminal window to see it.")


# ----------------------------------------------------------------- sounds
class Sounds(Dialog):
    def __init__(self, page):
        super().__init__(page, "Sounds", "The small sounds for notifications, warnings, the volume and plugging things in. They are "
                                         "made on your computer, nothing is downloaded.")
        self.pack = picker(look_sounds.PACKS, L.part("sounds") or "soft")
        self.pack.currentIndexChanged.connect(lambda _i: self.show_pack())
        self.fields(("Sounds:", self.pack))
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setColumnStretch(0, 1)
        self.own = []
        for i, (key, (name, _n, _t)) in enumerate(look_sounds.EVENTS.items()):
            g.addWidget(QLabel(T(name)), i, 0)
            g.addWidget(X.button(T("Play"), lambda _c=False, k=key: self.play(k), icon="media-playback-start"), i, 1)
            choose = X.button(T("Choose…"), lambda _c=False, k=key: self.choose(k), icon="document-open")
            g.addWidget(choose, i, 2)
            clear = X.button("", lambda _c=False, k=key: self.clear(k), icon="edit-undo")
            clear.setToolTip(T("Use Devium's sound"))
            g.addWidget(clear, i, 3)
            self.own.append((key, choose, clear))
        self.add(w)
        self.show_pack()
        self.finish(X.button(T("Use these sounds"), lambda: self.use("sounds", self.pack.currentData()), True, "dialog-ok"),
                    X.button(T("Back to normal"), lambda: self.use("sounds", None), icon="edit-undo"))

    def show_pack(self):
        mine = self.pack.currentData() == "mine"
        for key, choose, clear in self.own:
            choose.setVisible(mine)
            clear.setVisible(mine and look_sounds.file_of("mine", key) is not None)

    def play(self, key):
        self.work([os.path.join(L.LIB, "look_sounds.py"), "play", self.pack.currentData(), key], "")

    def choose(self, key):
        f, _x = QFileDialog.getOpenFileName(self, T("Choose a sound"), L.HOME, T("Sounds") + " (*.wav *.ogg *.oga)")
        if f:
            self.work([os.path.join(L.LIB, "look_sounds.py"), "own", key, f], "Saved.", lambda _ok: self.show_pack())

    def clear(self, key):
        self.work([os.path.join(L.LIB, "look_sounds.py"), "own", key], "", lambda _ok: self.show_pack())


# ----------------------------------------------------------------- dock
# ----------------------------------------------------------------- microphone and camera dots
class Dots(Dialog):
    def __init__(self, page):
        import devium_dots
        super().__init__(page, "Microphone and camera dots", "A dot shows on the taskbar while an app uses your microphone or camera. "
                                                             "When both are on they sit above each other, microphone on top. Point at them "
                                                             "to see which app it is.")
        now = devium_dots.colours()
        self.mic, self.camera = (ColourButton(now["mic"], self.show_it, T("Microphone (top)")),
                                 ColourButton(now["camera"], self.show_it, T("Camera (bottom)")))
        self.pic = QLabel()
        self.pic.setFixedHeight(76)
        self.add(self.pic, X.row(self.mic, self.camera))
        self.show_it()
        self.finish(X.button(T("Use these colours"), lambda: self.use("dots", {"mic": self.mic.value, "camera": self.camera.value}), True, "dialog-ok"),
                    X.button(T("Back to normal"), self.normal, icon="edit-undo"))

    def show_it(self):
        """The end of the taskbar with both dots on."""
        pix = QPixmap(1000, 152)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#2b323b"))
        p.drawRoundedRect(QRectF(300, 12, 400, 128), 40, 40)
        f = p.font()
        f.setPixelSize(44)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#ffffff"))
        p.drawText(QRectF(300, 12, 300, 128), Qt.AlignmentFlag.AlignCenter, "4:20 PM")
        p.setPen(Qt.PenStyle.NoPen)
        for y, c in ((46, self.mic.value), (86, self.camera.value)):
            p.setBrush(QColor(c))
            p.drawEllipse(QRectF(622, y, 22, 22))
        p.end()
        pix.setDevicePixelRatio(2)
        self.pic.setPixmap(pix)

    def normal(self):
        import devium_dots
        self.mic.set(devium_dots.NORMAL["mic"])
        self.camera.set(devium_dots.NORMAL["camera"])
        self.show_it()
        self.use("dots", None)


# ----------------------------------------------------------------- login screen
SDDM = "/usr/share/sddm/themes/devium"
CLOCKS = {"big": "Big", "thin": "Big and thin", "stacked": "Hours above minutes", "small": "Small", "none": "No clock"}


class Login(Dialog):
    def __init__(self, page):
        self.sddm = os.path.isdir(SDDM)
        super().__init__(page, "Login screen", "The screen where you type your password after starting the computer.")
        now = {}
        try:
            now = dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', open(os.path.join(SDDM, "theme.conf.user")).read(), re.M))
        except OSError:
            pass
        clocks = CLOCKS if self.sddm else {"big": "Show the time", "none": "No clock"}
        self.clock = picker(clocks, now.get("clock", "big"))
        self.hours = picker({"24": "24 hours (18:30)", "12": "12 hours (6:30)"}, now.get("hours", "24"))
        self.place = picker({"middle": "In the middle", "left": "On the left", "right": "On the right"}, now.get("place", "middle"))
        self.logo = QCheckBox(T("Show the Devium logo"))
        self.logo.setChecked(now.get("logo") != "off")
        self.welcome = QLineEdit(now.get("welcome", ""))
        self.welcome.setMaxLength(40)
        self.welcome.setPlaceholderText(T("Good morning (Devium's own)"))
        rows = [("Clock:", self.clock), ("Time:", self.hours), ("Clock and password box:", self.place)]
        self.fields(*rows, *([("Greeting:", self.welcome)] if self.sddm else []))
        if self.sddm:
            self.add(self.logo)
        self.picture = None
        self.pic_note = X.label(T("Picture: the one you have now"), "subtitle", wrap=False)
        self.add(X.row(X.button(T("Choose a picture…"), self.choose, icon="document-open"),
                       X.button(T("Devium's picture"), lambda: self.set_picture("default")), self.pic_note))
        self.greeter = shutil.which("sddm-greeter-qt6") or shutil.which("sddm-greeter")
        more = [X.button(T("Try it"), self.preview, icon="view-preview")] if self.sddm and self.greeter else []
        self.add(X.label(T("Saving asks for your password, because everyone who uses this computer sees this screen."), "subtitle"))
        self.finish(X.button(T("Save"), self.go, True, "dialog-ok"), *more,
                    X.button(T("Back to normal"), self.reset, icon="edit-undo"))

    def values(self):
        v = {"clock": self.clock.currentData(), "hours": self.hours.currentData(), "place": self.place.currentData()}
        if self.sddm:
            v.update(logo="on" if self.logo.isChecked() else "off", welcome=re.sub(r'["\\<>;=%]', "", self.welcome.text()).strip())
        return v

    def choose(self):
        f, _x = QFileDialog.getOpenFileName(self, T("Choose a picture"), L.HOME, T("Pictures") + PHOTOS)
        if f:
            self.set_picture(f)

    def set_picture(self, f):
        self.picture = f
        self.pic_note.setText(T("Picture:") + " " + (T("Devium's") if f == "default" else os.path.basename(f)[:40]))

    def go(self):
        X.root(self, T("Login screen"), "login-style", *[f"{k}={v}" for k, v in self.values().items()])
        if self.picture:
            X.RunDialog(self, T("Login screen"), "devium-wallpaper", ["login", self.picture]).exec()

    def reset(self):
        X.root(self, T("Login screen"), "login-style", "default")

    def preview(self):
        """SDDM can show a login screen in a window. It gets a copy of the theme with these choices."""
        old = getattr(self, "tmp", None)
        self.tmp = tempfile.TemporaryDirectory(prefix="devium-login-")
        if old:
            old.cleanup()
        theme = os.path.join(self.tmp.name, "devium")
        shutil.copytree(SDDM, theme)
        keep = []
        try:
            keep = [l for l in open(os.path.join(SDDM, "theme.conf.user")) if re.match(r"(accent2?|background)=", l)]
        except OSError:
            pass
        if self.picture:
            keep = [l for l in keep if not l.startswith("background=")]
            if self.picture != "default":
                keep.append(f"background={self.picture}\n")
        with open(os.path.join(theme, "theme.conf.user"), "w") as f:
            f.write("[General]\n" + "".join(keep) + "".join(f'{k}="{v}"\n' for k, v in self.values().items() if v))
        self.note.setText(T("The login screen opens like it will look. Close it with Alt+F4. It is only a preview: nothing is saved."))
        p = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("QT_IM_MODULE", "")
        p.setProcessEnvironment(env)
        p.start(self.greeter, ["--test-mode", "--theme", theme])


def Boot(page):
    import tools_design
    return tools_design.Boot(page)


def Lock(page):
    import tools_design
    return tools_design.Lock(page)


# ----------------------------------------------------------------- boot menu
class BootMenu(Dialog):
    """Pictures of the boot menu themes: click one, press Use. More come from a GitHub address or a file."""

    def __init__(self, page):
        super().__init__(page, "Boot menu", "The list where you pick Devium or Windows when the computer starts. It is normal GRUB until you pick something else.", 760)
        self.shots, self.list, self.picture = tempfile.TemporaryDirectory(), QListWidget(), ""
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setMovement(QListWidget.Movement.Static)
        self.list.setIconSize(QSize(208, 117))
        self.list.setGridSize(QSize(220, 150))
        self.list.setWordWrap(True)
        self.list.setMinimumHeight(330)
        self.list.itemSelectionChanged.connect(self.picked)
        self.list.itemDoubleClicked.connect(lambda _i: self.go())
        self.add(self.list)
        self.where = QLineEdit()
        self.where.setPlaceholderText("https://github.com/owner/name")
        self.where.returnPressed.connect(self.from_github)
        self.add(X.label(T("Add more themes"), "h2"),
                 X.label(T("Paste the GitHub address of a theme, or add the .zip or .tar file you downloaded, from gnome-look.org for example."), "subtitle"),
                 X.row(self.where, X.button(T("Add"), self.from_github, icon="list-add"), X.button(T("From a file…"), self.from_file, icon="document-open"),
                       stretch=False),
                 X.label(T("The pictures here are close to the real thing. Using one asks for your password. If it doesn't work, your old menu stays."), "subtitle"))
        self.use_it = X.button(T("Use it"), self.go, True, "dialog-ok")
        self.drop = X.button(T("Remove it from this list"), self.remove, icon="edit-delete")
        self.finish(X.button(T("Design your own…"), self.design, icon="draw-brush"), self.use_it, X.button(T("Back to normal"), lambda: X.root(self, T("Boot menu"), "grub-theme", "off"), icon="edit-undo"), self.drop)
        self.picked()
        QTimer.singleShot(0, self.fill)

    def fill(self, pick=""):
        self.list.clear()
        a, b = L.accent()
        for name in [*grub_theme.STYLES, *grub_theme.added()]:
            it = QListWidgetItem(T(grub_theme.STYLES.get(name, name)))
            it.setData(Qt.ItemDataRole.UserRole, name)
            shot = os.path.join(self.shots.name, f"{len(self.shots.name)}-{self.list.count()}.png")
            try:
                if name == "picture" and not self.picture:
                    it.setIcon(QIcon.fromTheme("insert-image"))
                else:
                    folder = os.path.join(self.shots.name, "t")
                    if name == "normal":
                        im = grub_theme.plain(416)
                    elif name in grub_theme.STYLES and name not in ("tux", "mine"):
                        im = grub_theme.preview(grub_theme.draw(name, folder, 960, 540, a, b, self.picture), 416, 960, 540)
                    else:
                        im = grub_theme.preview(grub_theme.ready(name), 416, 1280, 720, *([grub_theme.TUX_NAMES] if name == "tux" else []))
                    im.save(shot)
                    it.setIcon(QIcon(QPixmap(shot)))
            except (grub_theme.Problem, OSError, ValueError):
                it.setIcon(QIcon.fromTheme("image-missing"))
            self.list.addItem(it)
            if name == pick:
                self.list.setCurrentItem(it)
            QGuiApplication.processEvents()

    def name(self):
        it = self.list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else ""

    def picked(self):
        n = self.name()
        self.use_it.setEnabled(bool(n))
        self.drop.setVisible(bool(n) and n not in grub_theme.STYLES)

    def design(self):
        import tools_design
        tools_design.Menu(self).exec()
        self.fill("mine")

    def go(self):
        n = self.name()
        if n == "mine" and not os.path.exists(os.path.join(L.CONFIG, "boot-menu", "design.json")):
            return self.design()
        if n == "picture":
            f, _x = QFileDialog.getOpenFileName(self, T("Choose a picture"), L.HOME, T("Pictures") + PHOTOS)
            if not f:
                return
            self.picture = f
            self.fill("picture")
        if n:
            s = self.screen()
            size = s.size() * s.devicePixelRatio()
            X.RunDialog(self, T("Boot menu"), "devium-grub-theme",
                        ["use", f"--size={size.width()}x{size.height()}", n, *([os.path.realpath(self.picture)] if n == "picture" else [])]).exec()

    def from_github(self):
        if self.where.text().strip():
            self.bring(self.where.text().strip())

    def from_file(self):
        f, _x = QFileDialog.getOpenFileName(self, T("Choose a theme"), L.HOME, T("Themes") + " (*.zip *.tar *.tar.* *.tgz *.7z *.rar theme.txt)")
        if f:
            self.bring(f)

    def bring(self, where):
        before = set(grub_theme.added())

        def after(ok):
            if ok:
                self.where.clear()
                new = [n for n in grub_theme.added() if n not in before]
                self.fill(new[0] if new else "")
        self.work(["add", where], "Added. Pick it and press Use it.", after, "devium-grub-theme")

    def remove(self):
        self.work(["remove", self.name()], "Removed.", lambda _ok: self.fill(), "devium-grub-theme")


# ----------------------------------------------------------------- day and night, codes, widgets
class DayNight(Dialog):
    def __init__(self, page):
        super().__init__(page, "Day and night looks", "One look by day and another by night. Devium switches by itself at the times "
                                                      "you choose.")
        d = L.daynight()
        self.on = QCheckBox(T("Switch my look by itself"))
        self.on.setChecked(d["on"])
        self.time = {}
        for k in ("day", "night"):
            e = QTimeEdit(QTime.fromString(d[k], "HH:mm"))
            e.setDisplayFormat("h:mm AP")
            self.time[k] = e
        self.add(self.on)
        self.fields(("Day starts at:", self.time["day"]), ("Night starts at:", self.time["night"]))
        self.text = {}
        self.looks = d["looks"]
        for k, name in (("day", "Day look"), ("night", "Night look")):
            self.text[k] = X.label("", "subtitle")
            self.add(X.label(T(name), "h2"), self.text[k],
                     X.row(X.button(T("Use the look I have now"), lambda _c=False, k=k: self.keep(k), icon="document-save"),
                           X.button(T("Show it now"), lambda _c=False, k=k: self.show_now(k), icon="view-preview")))
        self.add(X.label(T("Set up your desktop the way you want it by day, press Use the look I have now, and do the same for "
                           "the night. If you skip this, you get your look now in light by day and in dark by night."), "subtitle"))
        self.show_looks()
        self.finish(X.button(T("Save"), self.go, True, "dialog-ok"))

    def show_looks(self):
        for k, l in self.text.items():
            l.setText(L.describe(self.looks[k]) if self.looks.get(k) else
                      T("Your look now, in light") if k == "day" else T("Your look now, in dark"))

    def keep(self, k):
        self.looks[k] = L.current_look()
        self.show_looks()
        self.note.setText(T("Press Save to keep it."))

    def save(self, on, then, done, after=None):
        L.store(L.DAYNIGHT, {"on": on, **{k: e.time().toString("HH:mm") for k, e in self.time.items()}, "looks": self.looks, "last": ""})
        self.work([STUDIO, *then], done, after)

    def go(self):
        on = self.on.isChecked()

        def after(_ok):
            self.looks = L.daynight()["looks"]
            self.show_looks()
        self.save(on, ["daynight", "on" if on else "off"], "Saved. It switches by itself now." if on else "Saved. It is off.", after)

    def show_now(self, k):
        if not self.looks.get(k):
            self.note.setText(T("Press Save first, then you can look at it."))
            return
        self.save(self.on.isChecked(), ["show", k], "This is it. Undo takes you back.")


class Codes(Dialog):
    """Your look as a code. You tick what goes in; whoever gets it ticks what they want from it."""

    def __init__(self, page):
        super().__init__(page, "Design codes", "Your design as a short code. Send it to a friend, or paste theirs. Your own pictures and where you live "
                                               "are not in it, and nothing goes to the internet.", 720)
        import look_screens
        self.look, there = None, L.yours()
        self.give, box = self.ticks(there, self.make)
        photos = sum(look_screens.photos(g, look_screens.mine(g)) for g in L.SCREENS if g in there)
        self.mine = QLineEdit()
        self.mine.setReadOnly(True)
        self.long = X.label("", "subtitle")
        self.add(X.label(T("Your code"), "h2"), X.label(T("What goes in it:"), "subtitle"), box,
                 X.row(X.button(T("All"), lambda: self.all(self.give, True)), X.button(T("Nothing"), lambda: self.all(self.give, False))))
        if photos:
            self.add(X.label(T("Your own pictures stay here: a code is too short for them."), "subtitle"))
        self.add(self.mine, X.row(X.button(T("Copy"), self.copy, True, "edit-copy"), self.long))
        self.theirs = QLineEdit()
        self.theirs.setPlaceholderText("DEVIUM2-…")
        self.about = X.label("", "subtitle")
        self.theirs.textChanged.connect(self.show_code)
        self.take, self.from_it = {}, QWidget()
        self.from_it.setLayout(QVBoxLayout())
        self.from_it.layout().setContentsMargins(0, 0, 0, 0)
        self.add(X.label(T("Use a code"), "h2"), self.theirs, self.about, self.from_it)
        self.go_btn = X.button(T("Use this design"), self.go, True, "dialog-ok")
        self.finish(self.go_btn)
        self.make()
        self.show_code("")

    def ticks(self, groups, act):
        """({group: its box}, all of them in two columns)"""
        w, out = QWidget(), {}
        g = QGridLayout(w)
        g.setContentsMargins(0, 0, 0, 0)
        for n, k in enumerate(groups):
            out[k] = c = QCheckBox(T(L.GROUPS[k][0]))
            c.setChecked(True)
            c.toggled.connect(act)
            g.addWidget(c, n // 2, n % 2)
        return out, w

    @staticmethod
    def all(ticks, on):
        for c in ticks.values():
            c.setChecked(on)

    def make(self, *_a):
        want = [k for k, c in self.give.items() if c.isChecked()]
        self.mine.setText(L.make_code(groups=want) if want else "")
        self.mine.setCursorPosition(0)
        self.long.setText(T("{n} letters").format(n=len(self.mine.text())) if want else T("Tick something first."))

    def copy(self):
        if self.mine.text():
            QGuiApplication.clipboard().setText(self.mine.text())
            self.note.setText(T("Copied."))

    def show_code(self, text):
        self.look = None
        try:
            self.look = L.read_code(text) if text.strip() else None
            self.about.setText(L.describe(self.look) if self.look else "")
        except ValueError as e:
            self.about.setText(T(str(e)))
        col = self.from_it.layout()
        while col.count():
            col.takeAt(0).widget().deleteLater()
        self.take = {}
        if self.look:
            col.addWidget(X.label(T("What you want from it:"), "subtitle"))
            self.take, box = self.ticks(L.in_look(self.look), self.ready)
            col.addWidget(box)
        self.ready()
        QTimer.singleShot(0, self.room)

    def room(self):
        """Make the window longer for the new ticks; on a small screen they scroll."""
        inner = self.area.widget()
        need = self.col.totalHeightForWidth(inner.width())
        inner.setMinimumHeight(need)
        self.resize(self.width(), min(max(self.height(), need + self.foot.sizeHint().height() + 24), self.screen().availableGeometry().height() - 60))

    def wanted(self):
        return [k for k, c in self.take.items() if c.isChecked()]

    def ready(self, *_a):
        self.go_btn.setEnabled(bool(self.wanted()))

    def go(self):
        want = self.wanted()

        def after(ok):
            import tools_design
            if ok and "boot" in want:
                tools_design.use_boot(self)
            if ok and "menu" in want:
                tools_design.use_menu(self)
            self.make()
        self.work([STUDIO, "use", self.theirs.text(), "only=" + ",".join(want)], "Done! If you don't like it, press Undo.", after)


def simple(title, intro, *cards, width=620):
    """A window with ready-made cards from tools_extra.py."""
    class Simple(Dialog):
        def __init__(self, page):
            super().__init__(page, title, intro, width)
            for c in cards:
                made = c(self)
                if made is not None:
                    self.add(made)
            self.finish()
    return Simple


def widgets(d):
    return X.widgets_card(d) if L.KDE else X.desk_widgets_card(d)


def pictures(d):
    if shutil.which("devium-wallpaper"):
        X.wallpapers_card(d)
    X.slideshow_card(d)


# ----------------------------------------------------------------- the page
def state_of(key, names=None):
    v = L.part(key)
    return T("Normal") if v is None else T(names[v]) if names else T("Changed")


def groups():
    """[(heading, [(name, icon, what it says now, the window it opens, is it for this desktop?), ...]), ...]"""
    d = L.daynight()
    clock = lambda t: QTime.fromString(t, "HH:mm").toString("h:mm AP")
    from layout_maker import LayoutMaker
    return [
        ("Desktop", [
            ("Wallpapers", "preferences-desktop-wallpaper", T("Your pictures, and a slideshow"),
             simple("Wallpapers", "The pictures on your desktop and lock screen.", pictures, width=680), True),
            ("Desktop widgets", "preferences-desktop-plasma", T("Clock, calendar, weather, battery, photo…"),
             simple("Desktop widgets", "A big clock, a calendar, the weather, your battery, photos, music and more, on your desktop.", widgets, width=760),
             L.KDE or shutil.which("devium-desk-widgets") is not None),
            ("Layout maker", "preferences-desktop-theme-global", T("Your own layout") if L.part("layout") else T("Build your own desktop: bars, buttons and widgets"),
             LayoutMaker, L.KDE),
            ("Day and night looks", "weather-clear-night", T("Off") if not d["on"] else f"{clock(d['day'])} / {clock(d['night'])}", DayNight, True),
            ("Microphone and camera dots", "audio-input-microphone", state_of("dots"), Dots, True),
            ("Sounds", "audio-volume-high", state_of("sounds", look_sounds.PACKS), Sounds, not L.HYPR),
        ]),
        ("Icons, windows and letters", [
            ("Icon shape", "preferences-desktop-icons", T(SHAPE_NAMES[L.part("shape") or "rounded"]), Shape, True),
            ("App icons", "preferences-desktop-emoticons", T("New apps get a Devium icon") if auto_icons.settings()["on"] else
             T("{n} changed").replace("{n}", str(len(devium_icons.app_choices()))), Apps, True),
            ("Icon colours", "color-picker", T("The same as your accent, or their own"),
             simple("Icon colours", "The colours of the Devium icons, and of websites you installed as apps.", X.icon_colour_card, X.web_icons_card), True),
            ("Folder colours", "folder", state_of("folders"), Folders, True),
            ("Window corners" if L.HYPR else "Window buttons and corners", "preferences-system-windows", state_of("windows"), Windows, True),
            ("Pointer", "input-mouse", state_of("pointer"), Pointer, True),
            ("Fonts", "preferences-desktop-font", (L.part("fonts") or {}).get("ui") or state_of("fonts"), Fonts, True),
            ("Terminal colours", "utilities-terminal", state_of("terminal", look_terminal.THEMES), Terminal, True),
        ]),
        ("When you start and unlock", [
            ("Lock screen", "system-lock-screen", T("Your own, with widgets") if lock_screen.on() else T("Design your own: clock, widgets, pictures"), Lock, L.KDE),
            ("Login screen", "system-users", T("Clock, layout, greeting and picture"), Login,
             os.path.isdir(SDDM) or os.path.exists("/etc/lightdm/lightdm-gtk-greeter.conf")),
            ("Boot screen", "system-reboot", T("Design your own: bar, colours, pictures, words"), Boot, shutil.which("plymouth") is not None),
            ("Boot menu", "view-list-details", T("Themes for the list where you pick Devium or Windows"), BootMenu, grub_theme.available()),
        ]),
        ("Share", [
            ("Design codes", "emblem-shared", T("Your design as a short code, with what you want in it, or a friend's"), Codes, True),
            ("Look files", "document-save", T("Your look with your wallpaper, as one file"),
             simple("Look files", "Send your look to a friend, or use theirs.", X.share_look_card), True),
        ]),
    ]


def features():
    """Every window of this page."""
    return [("Accent", "color-picker", "", Accent, True)] + [f for _name, group in groups() for f in group]


class AccentCard(QWidget):
    """The colour everything uses: one colour, or two that flow into each other."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(8)
        self.bar = QLabel()
        self.bar.setFixedHeight(18)
        self.bar.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.bar.setScaledContents(True)
        self.login = QCheckBox(T("On the login screen too (asks for your password)"))
        self.login.setVisible(os.path.isdir(LOGIN_THEME))
        col.addWidget(X.label(T("Accent colour"), "h2"))
        col.addWidget(self.bar)
        self.choices = []
        for title, colours in (("One colour", X.ACCENTS), ("Two-tone", X.TWO_TONE)):
            col.addWidget(X.label(T(title), "subtitle"))
            made = []
            for name, a, b in colours:
                c = QPushButton(T(name))
                c.setIcon(X.swatch(a, b))
                c.setIconSize(QSize(26, 26))
                c.setMinimumHeight(42)
                c.setCheckable(True)
                c.clicked.connect(lambda _c=False, a=a, b=b: self.pick(a, b))
                made.append(c)
                self.choices.append((c, a, b))
            col.addWidget(Columns(made, 128, 5))
        self.note = X.label("", "subtitle")
        self.more = [X.button(T("Make my own two-tone…"), lambda: Accent(page).exec(), icon="color-picker"), X.button(T("Any one colour…"), self.custom),
                     X.button(T("Match my wallpaper"), self.wallpaper, icon="preferences-desktop-wallpaper")]
        col.addLayout(X.row(*self.more))
        col.addWidget(self.login)
        col.addWidget(self.note)

    def show_state(self):
        now = tuple(L.accent())
        self.bar.setPixmap(gradient(*now, 600, 18))
        for c, a, b in self.choices:
            c.setChecked((a, b) == now)

    def custom(self):
        c = QColorDialog.getColor(QColor(L.accent()[0]), self, T("Pick any colour"))
        if c.isValid():
            self.pick(c.name(), X.second_colour(c.name()))

    def wallpaper(self):
        try:
            c = X.accent_from_image(X.wallpaper_path())
        except Exception:
            c = None
        self.pick(c, X.second_colour(c)) if c else self.note.setText(T("Couldn't find a colour in the wallpaper."))

    def pick(self, a, b):
        self.page.run([STUDIO, "accent", a, b] + (["login"] if self.login.isChecked() else []), self.note,
                      T("Done! Devium apps use the new colours next time you open them."))
        self.show_state()

    def busy(self, on):
        for w in [c for c, _a, _b in self.choices] + self.more:
            w.setEnabled(not on)


def make_page(win):
    page = X.Page(T("Make it yours"), T("Every way to change how Devium looks. Nothing here is on until you use it, and you can undo "
                                        "every change to your desktop."))
    undo = X.button(T("Undo"), lambda: page.run([STUDIO, "undo"], note), icon="edit-undo")
    redo = X.button(T("Redo"), lambda: page.run([STUDIO, "redo"], note), icon="edit-redo")
    note = X.label("", "subtitle")
    page.tiles, page.busy = {}, None

    def run(args, where, done=""):
        """Run one change in the background; everything on the page that changes the look waits for it."""
        if page.busy is not None:
            return
        page.busy = p = QProcess(page)
        for b in (undo, redo):
            b.setEnabled(False)
        accent.busy(True)
        where.setText(T("Working…"))

        def finished(code=1, _status=None):
            if page.busy is None:
                return
            page.busy = None
            accent.busy(False)
            where.setText(done if code == 0 else T("That didn't work."))
            show_state()
        p.finished.connect(finished)
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and finished())
        p.start("python3", args)

    page.run, accent = run, AccentCard(page)
    page.add(X.card(X.row(undo, redo), note))
    page.add(X.card(accent))
    grids = {}

    def show_state():
        h = L.load(L.HISTORY, {})
        a, b = h.get("undo", []), h.get("redo", [])
        undo.setEnabled(bool(a) and page.busy is None)
        redo.setEnabled(bool(b) and page.busy is None)
        note.setText(T("Last change:") + f" {T(a[-1]['what'])}, {L.ago(a[-1]['when'])}" if a else T("Nothing to undo yet."))
        accent.show_state()
        for title, group in groups():
            for name, icon, text, window, here in group:
                if not here:
                    continue
                if name in page.tiles:
                    page.tiles[name].findChildren(QLabel, "subtitle")[0].setText(text)
                    continue
                if title not in grids:
                    page.add(X.label(T(title), "h2"))
                    grids[title] = page.add(Columns(least=250, most=3, gap=10))
                page.tiles[name] = grids[title].add(win_tile(T(name), text, icon, lambda _c=False, w=window: w(page).exec()))

    show_state()

    def on_show():
        if page.busy is None:
            show_state()

    page.show_state, page.on_show = show_state, on_show
    more = [X.button(T("Tweaks"), lambda: ui.launch("devium-setup-wizard", "--customise"), True, "preferences-desktop-theme")]
    if L.KDE:
        more += [X.button(T("Light, dark and themes"), lambda: ui.launch("systemsettings", "kcm_colors"), icon="preferences-desktop-color")]
    page.add(X.card(X.label(T("Even more"), "h2"), X.label(T("Dozens of small tweaks: see-through and wobbly windows, hot corners, a bigger pointer, "
                                                            "night light and more."), "subtitle"), X.row(*more)))
    import base_dialog
    page.add(X.card(X.label(T("Start again"), "h2"),
                    X.label(T("Dock gone, or the theme looks broken? This puts the desktop back to how Devium starts. Your files and apps stay."), "subtitle"),
                    X.row(X.button(T("Reset desktop"), lambda: X.reset_desktop(page), icon="edit-undo")), base_dialog.Box(page, on_show)))
    page.finish()
    return page


win_tile = None      # the big tile from Devium Tools (devium-tools sets it)
