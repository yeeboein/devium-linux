"""The editor for the boot screen and the lock screen (Devium Tools > Make it yours): a small copy of the screen where you drag things
around, a list to add more, and everything you can change about the one you picked."""
import copy
import hashlib
import json
import os
import shutil
import tempfile

from PyQt6.QtCore import QObject, QSize, Qt, QTimer, QUrl, pyqtSlot
from PyQt6.QtGui import QColor, QFontDatabase, QImageReader
from PyQt6.QtWidgets import (QBoxLayout, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
                             QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

import boot_screen
import lock_screen
import look_studio as L
import tools_extra as X
from devium_i18n import T

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURES = " (*.png *.jpg *.jpeg *.webp *.gif)"
THINGS = {"logo": "Devium logo", "picture": "Picture or GIF", "text": "Your own words", "bar": "Loading bar", "ring": "Spinning ring", "dots": "Dots",
          "clock": "Clock", "date": "Date", "greeting": "Good morning", "weather": "Weather", "battery": "Battery", "music": "Music that plays",
          "calendar": "Calendar", "box": "Glass box"}
NAMES = {"size": "Size", "tint": "Its own colour", "colour": "Colour", "colour2": "Second colour", "rail": "Colour of the empty part", "font": "Letters",
         "bold": "Bold", "text": "Words", "round": "Round corners", "width": "Length", "thick": "Thickness", "count": "How many", "opacity": "How solid",
         "motion": "Movement", "face": "Kind of clock", "twelve": "12 hours", "seconds": "Seconds", "shadow": "Soft shadow", "short": "Short",
         "name": "With your name", "look": "How it looks", "place": "Place (empty: where you are)", "imperial": "°F and miles", "height": "Height",
         "see": "See-through", "kind": "Background", "top": "Colour at the top", "bottom": "Colour at the bottom", "dim": "Darker", "blur": "Blur"}
PERCENT = {"size", "opacity", "see", "dim", "blur"}
SAMPLE = {"battery": {"battery": 82, "charging": True}, "music": {"title": "Your song", "artist": "Who sings it", "status": "Paused", "position": 60, "length": 180},
          "weather": {"ok": True, "place": "Your place", "icon": "🌤️", "text": "Mostly clear", "temp": "17°", "feels": "Feels 16°", "wind": "9 km/h", "humidity": "64%",
                      "uv": 3, "sun": "☀ 06:12  ☾ 20:41", "days": [{"day": d, "icon": i, "hi": h, "lo": n} for d, i, h, n in (
                          ("Today", "🌤️", "18°", "9°"), ("Thu", "🌧️", "15°", "8°"), ("Fri", "⛅", "16°", "7°"), ("Sat", "☀️", "20°", "10°"), ("Sun", "☀️", "21°", "11°"))]}}


class Listener(QObject):
    """The signals of the screen in QML."""

    def __init__(self, editor):
        super().__init__(editor)
        self.e = editor

    @pyqtSlot(int)
    def picked(self, n):
        self.e.pick(n)

    @pyqtSlot(int, float, float)
    def moved(self, n, x, y):
        self.e.change(n, x=round(x, 4), y=round(y, 4))

    @pyqtSlot()
    def remove(self):
        self.e.remove()


def make_stage(kind):
    from PyQt6.QtQuickWidgets import QQuickWidget
    s = QQuickWidget()
    s.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
    s.engine().addImportPath(os.path.join(HERE, "../qt6/qml"))
    s.setClearColor(QColor("#101317"))
    s.setSource(QUrl.fromLocalFile(os.path.join(HERE, "design/Stage.qml")))
    if s.rootObject() is None:
        raise RuntimeError("; ".join(e.toString() for e in s.errors()) or "no picture of the screen")
    s.rootObject().setProperty("kind", kind)
    s.setMinimumSize(300, 170)
    s.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    s.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    return s


class Editor(QDialog):
    """kind: "boot" or "lock". model: boot_screen or lock_screen, which know what is allowed."""

    def __init__(self, page, kind, model, title, intro, design, folder):
        super().__init__(page)
        self.page, self.kind, self.model, self.proc = page, kind, model, None
        self.setWindowTitle(T(title))
        self.tmp = tempfile.TemporaryDirectory(prefix="devium-design-")
        self.pictures = os.path.join(self.tmp.name, "pictures")      # copies: nothing of yours changes until you save
        shutil.copytree(folder, self.pictures) if os.path.isdir(folder) else os.makedirs(self.pictures)
        self.design, self.start = design, copy.deepcopy(design)
        self.n, self.past, self.future, self.drawn, self.count = -1, [], [], {}, 0
        ready = self.model.ready(*L.accent()) if kind == "boot" else self.model.ready()
        self.ready = ready

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 14)
        outer.addWidget(X.label(T(title), "title"))
        outer.addWidget(X.label(T(intro), "subtitle"))
        self.start_box = QComboBox()
        self.start_box.addItem(T("Start from…"))
        for key, (name, _d) in ready.items():
            self.start_box.addItem(T(name), key)
        self.start_box.activated.connect(self.start_from)
        self.add_btn = X.button(T("Add"), lambda: None, True, "list-add")
        menu = QMenu(self.add_btn)
        for t in model.KINDS:
            menu.addAction(T(THINGS[t]), lambda t=t: self.add(t))
        self.add_btn.setMenu(menu)
        tool = lambda icon, tip, act: self.tip(X.button("", act, icon=icon), tip)
        self.back_btn, self.again_btn = tool("edit-undo", "Undo", lambda: self.step(self.past, self.future)), tool("edit-redo", "Do it again", lambda: self.step(self.future, self.past))
        self.play = QCheckBox(T("Move"))
        self.play.setChecked(True)
        self.play.toggled.connect(lambda on: self.root.setProperty("playing", on))
        outer.addLayout(X.row(self.add_btn, self.start_box, self.back_btn, self.again_btn, self.play))
        self.middle = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.stage = make_stage(kind)
        self.root = self.stage.rootObject()
        self.ear = Listener(self)
        self.root.picked.connect(self.ear.picked)
        self.root.moved.connect(self.ear.moved)
        self.root.remove.connect(self.ear.remove)
        self.middle.addWidget(self.stage, 3)
        self.side = QScrollArea()
        self.side.setWidgetResizable(True)
        self.side.setFrameShape(QScrollArea.Shape.NoFrame)
        self.side.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.side.setMinimumSize(250, 150)
        self.middle.addWidget(self.side, 2)
        outer.addLayout(self.middle, 1)
        self.note = X.label("", "subtitle")
        outer.addWidget(self.note)
        self.save_btn = X.button(T("Save and use it"), self.save, True, "dialog-ok")
        self.normal_btn = X.button(T("Back to normal"), self.normal, icon="edit-undo")
        self.foot = [self.save_btn, *self.extra(), self.normal_btn]
        outer.addLayout(X.row(*self.foot, X.button(T("Close"), self.reject)))
        room = self.screen().availableGeometry() if self.screen() else None
        size = self.screen().size() if self.screen() else QSize(1920, 1080)
        self.root.setProperty("shape", max(1.0, min(3.6, size.width() / max(1, size.height()))))
        self.root.setProperty("accent", QColor(L.accent()[0]))
        self.resize(min(1060, room.width() - 40) if room else 1060, min(700, room.height() - 60) if room else 700)
        self.show_all()
        self.pick(-1)

    @staticmethod
    def tip(b, text):
        b.setToolTip(T(text))
        return b

    def extra(self):
        return []

    # ------------------------------------------------------------- the picture
    def show_all(self):
        """Draw the design on the little screen."""
        back = self.design["back"]
        self.root.setProperty("back", {**back, "dim": back["dim"], "blur": back.get("blur", 0)})
        pic = os.path.join(self.pictures, back["picture"]) if back["picture"] else getattr(self.model, "OURS", "") if self.kind == "lock" else ""
        self.root.setProperty("picture", pic if back["kind"] == "picture" else "")
        if self.kind == "lock":
            name = os.environ.get("USER", "").title()
            self.root.setProperty("feeds", {**SAMPLE, "name": name, "folder": self.pictures})
            self.root.setProperty("items", self.design["items"])
        else:
            self.root.setProperty("items", [self.art(i) for i in self.design["items"]])
        self.root.setProperty("selected", self.n)
        self.back_btn.setEnabled(bool(self.past))
        self.again_btn.setEnabled(bool(self.future))
        self.add_btn.setEnabled(len(self.design["items"]) < self.model.MOST)

    def art(self, item):
        """The same pictures the real boot screen gets, drawn again only when something about them changed."""
        look = {k: v for k, v in item.items() if k not in ("x", "y", "opacity")}
        look["motion"] = look["motion"] == "spin"
        key = json.dumps(look, sort_keys=True)
        if key not in self.drawn:
            files, size = [], (1, 1)
            try:
                for n, im in enumerate(boot_screen.draw(item, 1.0, self.pictures)):
                    self.count += 1
                    f = os.path.join(self.tmp.name, f"{self.count}.png")
                    im.save(f, compress_level=1)
                    files.append("file://" + f)
                    size = im.size if n == 0 else size
            except (OSError, ValueError) as e:
                self.note.setText(T("That picture can't be used:") + f" {e}")
            self.drawn[key] = {"files": files, "w": size[0], "h": size[1]}
        return {**item, **self.drawn[key]}

    # ------------------------------------------------------------- changing it
    def keep(self, what=None):
        """Remember how it was. Moving one slider is one step, not a hundred."""
        if what is None or what != getattr(self, "last", None):
            self.past = self.past[-60:] + [copy.deepcopy(self.design)]
        self.future, self.last = [], what

    def step(self, a, b):
        if a:
            b.append(copy.deepcopy(self.design))
            self.design, self.last = a.pop(), None
            self.pick(min(self.n, len(self.design["items"]) - 1))

    def change(self, n, **new):
        self.keep((n, *new))
        (self.design["items"][n] if n >= 0 else self.design["back"]).update(new)
        self.show_all()

    def pick(self, n):
        self.n = n if 0 <= n < len(self.design["items"]) else -1
        self.last = None
        self.show_all()
        QTimer.singleShot(0, self.fill)      # not while the click is still going on

    def start_from(self, i):
        key = self.start_box.itemData(i)
        self.start_box.setCurrentIndex(0)
        if key:
            self.keep()
            self.design = copy.deepcopy(self.ready[key][1])
            self.pick(-1)

    def add(self, kind):
        new = {"type": kind}
        if kind == "picture":
            name = self.choose()
            if not name:
                return
            new["picture"] = name
        if kind == "text":
            words, ok = QInputDialog.getText(self, T("Your own words"), T("What should it say?"))
            if not ok or not words.strip():
                return
            new["text"] = words
        a, b = L.accent()
        if self.kind == "boot" and kind in ("logo", "bar", "ring", "dots"):
            new.update(colour=a, colour2=b)
        near = .5 if kind in ("clock", "date") else .3
        new.update(x=.5, y=near + .05 * (len(self.design["items"]) % 8))
        made = self.model.clean({"back": {}, "items": [new]})["items"]
        if made:
            self.keep()
            self.design["items"].append(made[0])
            self.pick(len(self.design["items"]) - 1)

    def choose(self):
        """A picture of yours, copied next to the design. Its name there, or None."""
        f, _x = QFileDialog.getOpenFileName(self, T("Choose a picture"), L.HOME, T("Pictures") + PICTURES)
        return self.take(f) if f else None

    def take(self, f):
        try:
            data = open(f, "rb").read(60_000_001)
            gif = data[:4] == b"GIF8"
            if len(data) > 60_000_000 or not QImageReader(f).canRead():
                raise ValueError
            name = hashlib.sha256(data).hexdigest()[:16] + (".gif" if gif else ".png")
            to = os.path.join(self.pictures, name)
            if gif:
                with open(to, "wb") as out:
                    out.write(data)
            else:
                from PIL import Image, ImageOps
                im = ImageOps.exif_transpose(Image.open(f))
                im.thumbnail((3840, 3840))
                im.convert("RGBA" if im.mode in ("RGBA", "LA", "P", "PA") else "RGB").save(to, compress_level=3)
            return name
        except (OSError, ValueError, SyntaxError):
            self.note.setText(T("That picture can't be used. Try a PNG, JPG, WebP or GIF."))
            return None

    def remove(self):
        if self.n >= 0:
            self.keep()
            self.design["items"].pop(self.n)
            self.pick(-1)

    def twice(self):
        if self.n >= 0 and len(self.design["items"]) < self.model.MOST:
            self.keep()
            one = copy.deepcopy(self.design["items"][self.n])
            one.update(x=min(1, one["x"] + .03), y=min(1, one["y"] + .05))
            self.design["items"].append(one)
            self.pick(len(self.design["items"]) - 1)

    def layer(self, by):
        items, to = self.design["items"], self.n + by
        if self.n >= 0 and 0 <= to < len(items):
            self.keep()
            items[self.n], items[to] = items[to], items[self.n]
            self.pick(to)

    # ------------------------------------------------------------- what you can change
    def fill(self):
        """The panel next to the screen: the list, and every setting of what you picked."""
        import tools_studio as S
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(4, 0, 8, 0)
        which = QComboBox()
        which.addItem(T("The background"), -1)
        for n, i in enumerate(self.design["items"]):
            which.addItem(T(THINGS[i["type"]]) + (f": {i['text'][:24]}" if i["type"] == "text" else ""), n)
        which.setCurrentIndex(self.n + 1)
        which.activated.connect(lambda i: self.pick(i - 1))
        col.addWidget(which)
        now = self.design["items"][self.n] if self.n >= 0 else self.design["back"]
        if self.n >= 0:
            t = lambda icon, tip, act: self.tip(X.button("", act, icon=icon), tip)
            col.addLayout(X.row(t("edit-delete", "Take it away", self.remove), t("edit-copy", "Another one like this", self.twice),
                                t("go-up", "In front of the others", lambda: self.layer(1)), t("go-down", "Behind the others", lambda: self.layer(-1)),
                                X.button(T("Middle"), lambda: (self.change(self.n, x=.5), self.fill()))))
        w = QWidget()
        g = QGridLayout(w)
        g.setContentsMargins(0, 4, 0, 0)
        g.setColumnStretch(1, 1)
        rules = {**self.model.KINDS[now["type"]], **self.model.COMMON} if self.n >= 0 else self.model.BACK
        for key, rule in rules.items():
            if key in ("x", "y") or not self.useful(now, key):
                continue
            field = self.field(S, key, rule, now)
            if isinstance(field, QCheckBox):
                g.addWidget(field, g.rowCount(), 0, 1, 2)
            else:
                name = QLabel(T(NAMES.get(key, "Picture")))
                name.setWordWrap(True)
                row = g.rowCount()
                g.addWidget(name, row, 0)
                g.addWidget(field, row, 1)
        col.addWidget(w)
        if self.kind == "lock" and now.get("type") in ("weather", "music"):
            col.addWidget(X.label(T("Anyone who walks past can see this while your computer is locked."), "subtitle"))
        if self.kind == "boot" and now.get("type") == "bar":
            col.addWidget(X.label(T("The bar fills while your computer starts."), "subtitle"))
        col.addStretch(1)
        self.side.setWidget(inner)

    def useful(self, now, key):
        """Not every setting does something all the time."""
        if self.n < 0:
            return key == "kind" or (key in ("top", "bottom")) == (now["kind"] == "colour")
        if now["type"] == "logo" and key == "colour":
            return now["tint"]
        if now["type"] in ("weather", "battery") and key == "colour":
            return now["look"] == "small"
        if now["type"] == "clock" and now["face"] == "hands" and key in ("twelve", "font", "bold", "shadow"):
            return False
        return not (now["type"] == "clock" and (now["face"], key) in (("thin", "bold"), ("stacked", "seconds")))

    def field(self, S, key, rule, now):
        n, first = self.n, rule[0]
        redraw = key in ("kind", "tint", "look", "face")

        def put(v):
            self.change(n, **{key: v})
            if redraw:
                QTimer.singleShot(0, self.fill)
        if key == "picture":
            b = X.button(T("Choose…"), lambda: (lambda name: name and put(name))(self.choose()), icon="document-open")
            if n >= 0 or self.kind == "boot":
                return b
            both = QWidget()
            r = X.row(b, X.button(T("Devium's"), lambda: put("")))
            r.setContentsMargins(0, 0, 0, 0)
            both.setLayout(r)
            return both
        if isinstance(first, bool):
            c = QCheckBox(T(NAMES[key]))
            c.setChecked(now[key])
            c.toggled.connect(put)
            return c
        if len(rule) == 3:
            s, holder = S.slider(rule[1], rule[2], int(now[key]), " %" if key in PERCENT else "")
            s.setMinimumWidth(80)
            s.valueChanged.connect(put)
            return holder
        if len(rule) == 2:
            box = S.picker(rule[1], now[key])
            box.setMinimumWidth(80)
            box.currentIndexChanged.connect(lambda _i: put(box.currentData()))
            return box
        if first.startswith("#"):
            b = S.ColourButton(now[key], lambda: put(b.value))
            return b
        if key == "font":
            box = QComboBox()
            # the boot files only find the fonts everyone on this computer has
            names = sorted(f for f in QFontDatabase.families() if not QFontDatabase.isPrivateFamily(f))
            box.addItems(names)
            box.setMinimumWidth(80)
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setCurrentIndex(max(0, box.findText(now[key])))
            box.activated.connect(lambda _i: put(box.currentText()))
            return box
        line = QLineEdit(now[key])
        line.setMaxLength(80)
        line.textEdited.connect(put)
        return line

    # ------------------------------------------------------------- saving
    def write(self, folder):
        """The design and only the pictures that are in it."""
        os.makedirs(folder, exist_ok=True)
        design = self.model.clean(self.design)
        used = {i["picture"] for i in design["items"] if i.get("picture")} | ({design["back"]["picture"]} - {""})
        return design, used

    def put_pictures(self, used, folder):
        os.makedirs(folder, exist_ok=True)
        for name in os.listdir(folder):
            if self.model.PICTURE.fullmatch(name) and name not in used:
                os.remove(os.path.join(folder, name))
        for name in used:
            if not os.path.exists(os.path.join(folder, name)):
                shutil.copyfile(os.path.join(self.pictures, name), os.path.join(folder, name))

    def reject(self):
        if self.proc is not None:
            return
        if self.design != self.start and QMessageBox.question(self, T("Close"), T("You changed something. Close without saving it?")) != QMessageBox.StandardButton.Yes:
            return
        super().reject()

    def closeEvent(self, e):
        self.reject()
        e.setAccepted(not self.isVisible())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        tall = self.width() < 700
        self.middle.setDirection(QBoxLayout.Direction.TopToBottom if tall else QBoxLayout.Direction.LeftToRight)


class Boot(Editor):
    FOLDER = os.path.join(L.CONFIG, "boot-screen")

    def __init__(self, page):
        try:
            design = boot_screen.clean(json.load(open(os.path.join(self.FOLDER, "design.json"))))
        except (OSError, ValueError):
            design = copy.deepcopy(boot_screen.ready(*L.accent())["breathe"][1])
        super().__init__(page, "boot", boot_screen, "Boot screen", "What you see while the computer starts. Drag things where you want them, click one to change "
                         "it, and add as much as you like.", design, self.FOLDER)
        self.note.setText(T("Saving asks for your password and takes about a minute. If anything fails, the boot screen you have now stays."))

    def save(self):
        design, used = self.write(self.FOLDER)
        self.put_pictures(used, self.FOLDER)
        with open(os.path.join(self.FOLDER, "design.json"), "w") as f:
            json.dump(design, f, indent=1)
        with open(os.path.join(self.FOLDER, "screen"), "w") as f:
            f.write(str(int(self.screen().size().height() * self.screen().devicePixelRatio())))
        self.start = copy.deepcopy(self.design)
        X.root(self, T("Boot screen"), "boot-style", "design", self.FOLDER)

    def normal(self):
        X.root(self, T("Boot screen"), "boot-style", "devium")


class Lock(Editor):
    def __init__(self, page):
        design = lock_screen.saved() or copy.deepcopy(lock_screen.ready()["big"][1])
        super().__init__(page, "lock", lock_screen, "Lock screen", "What you see while your computer is locked. Drag things where you want them, click one to "
                         "change it, and add clocks, widgets, words and pictures. KDE's own password box stays on top, so it is as safe as before.",
                         design, lock_screen.PICTURES)

    def extra(self):
        return [X.button(T("Try it"), self.test, icon="view-preview")]

    def run(self, args, done):
        from PyQt6.QtCore import QProcess
        if self.proc is not None:
            return
        self.proc = p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        for b in self.foot:
            b.setEnabled(False)
        self.note.setText(T("Working…"))

        def finished(code=1, _status=None):
            if self.proc is None:
                return
            out = bytes(p.readAll()).decode(errors="replace").strip()
            self.proc = None
            for b in self.foot:
                b.setEnabled(True)
            self.note.setText(done if code == 0 else T(out.splitlines()[-1] if out else "That didn't work."))
            self.page.show_state()
        p.finished.connect(finished)
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and finished())
        p.start("python3", [os.path.join(HERE, "lock_screen.py"), *args])

    def file(self, folder):
        design, used = self.write(folder)
        path = os.path.join(folder, "lock-try.json")
        with open(path, "w") as f:
            json.dump(design, f)
        return path, used

    def test(self):
        path, used = self.file(os.path.join(self.tmp.name, "try"))
        self.put_pictures(used, os.path.join(self.tmp.name, "try", "lock-pictures"))
        self.note.setText("")
        self.run(["try", path], "")

    def save(self):
        path, used = self.file(self.tmp.name)
        self.put_pictures(used, lock_screen.PICTURES)
        self.start = copy.deepcopy(self.design)
        self.run(["use", path], T("Done! Lock your screen with Meta+L to see it."))

    def normal(self):
        self.run(["off"], T("Done! KDE's own lock screen is back."))
