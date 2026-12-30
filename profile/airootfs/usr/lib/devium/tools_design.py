"""The editor for the lock screen, the boot screen and the boot menu (Devium Tools > Make it yours): ready designs and everything you can add on
the left, a small copy of the screen where you drag, pull and turn things in the middle, and all their settings on the right."""
import copy
import hashlib
import json
import os
import shutil
import tempfile

from PyQt6.QtCore import Q_ARG, Q_RETURN_ARG, QMetaObject, QObject, QSize, Qt, QTimer, QUrl, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QImageReader
from PyQt6.QtWidgets import (QBoxLayout, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,
                             QPlainTextEdit, QScrollArea, QSizePolicy, QTabWidget, QVBoxLayout, QWidget)

import boot_screen
import boot_screen as B
import design_kit
import grub_design
import lock_screen
import look_screens
import look_studio as L
import tools_extra as X
from devium_i18n import T

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURES = " (*.png *.jpg *.jpeg *.webp *.gif)"
THINGS = {"logo": "Devium logo", "picture": "Picture or GIF", "text": "Words", "shape": "Shape", "bar": "Loading bar", "percent": "How far, in %", "ring": "Spinning ring",
          "dots": "Dots", "clock": "Clock", "date": "Date", "greeting": "Good morning", "weather": "Weather", "battery": "Battery", "music": "Music that plays",
          "calendar": "Calendar", "box": "Glass box", "me": "Your own picture", "password": "Password box", "menu": "The list", "count": "Seconds left"}
ICONS = {"picture": "insert-image", "logo": "start-here", "clock": "clock", "date": "view-calendar-day", "greeting": "weather-clear", "weather": "weather-few-clouds",
         "battery": "battery-good", "music": "media-playback-start", "calendar": "view-calendar", "box": "draw-rectangle", "me": "user-identity", "bar": "view-media-track",
         "percent": "chronometer", "ring": "view-refresh", "dots": "view-more-horizontal", "count": "chronometer"}
NAMES = {"size": "Size", "tint": "Its own colour", "colour": "Colour", "colour2": "Second colour", "rail": "Colour of the empty part", "font": "Letters",
         "bold": "Bold", "text": "Words", "round": "Round corners", "width": "Width", "thick": "Thickness", "count": "How many", "opacity": "How solid",
         "motion": "Movement", "face": "Kind of clock", "twelve": "12 hours", "seconds": "Seconds", "shadow": "Soft shadow", "short": "Short",
         "name": "With your name", "look": "How it looks", "place": "Place (empty: where you are)", "imperial": "°F and miles", "height": "Height",
         "see": "See-through", "kind": "Background", "top": "Colour at the top", "bottom": "Colour at the bottom", "dim": "Darker", "blur": "Blur",
         "turn": "Turned", "shape": "Shape", "way": "Colours go", "line": "Line around it", "line_colour": "Colour of the line", "glow": "Glow", "italic": "Slanted", "caps": "ALL BIG LETTERS",
         "align": "Lines start", "space": "Space between letters", "edge": "Edge around the letters", "edge_colour": "Colour of the edge", "flip": "Mirrored",
         "from": "It fills", "ink": "Colour of the letters", "dot": "Size of the dots", "arrow": "Arrow button", "eye": "Eye button (show what you type)",
         "person": "Your picture and name above it", "buttons": "Sleep and Switch User below it", "bottom": "Keyboard and battery at the bottom", "soft": "Blur everything while you type",
         "ink2": "Colour of the picked name", "pick": "Colour behind the picked name", "pick2": "Second colour behind it", "row": "Height of a line", "gap": "Space between lines",
         "icons": "Small pictures", "paper": "Colour of the box", "letters": "Size of the letters"}
PERCENT = {"size", "opacity", "see", "dim", "blur", "glow", "space", "edge"}
WORDS = [("Big title", {"size": 260, "bold": True}), ("Title", {"size": 150, "bold": True}), ("Small text", {"size": 70, "bold": False}), ("WIDE", {"size": 120, "bold": False, "space": 35, "caps": True}),
         ("Neon", {"size": 200, "bold": True, "colour": "#ff5fd2", "glow": 90}), ("Outline", {"size": 220, "bold": True, "colour": "#ffffff", "edge": 7, "edge_colour": "#111111"}),
         ("Slanted", {"size": 170, "italic": True}), ("Typewriter", {"size": 100, "bold": False, "font": "Noto Sans Mono"}), ("Old book", {"size": 170, "bold": False, "font": "Noto Serif"}),
         ("Pop", {"size": 230, "bold": True, "colour": "#ffd23f", "edge": 9, "edge_colour": "#e4572e", "turn": -6})]
LINES = [("line", {"shape": "square", "width": 500, "height": 6}), ("ring", {"shape": "circle", "line": 10, "width": 260, "height": 260}),
         ("frame", {"shape": "square", "line": 8, "width": 400, "height": 260, "round": 8}), ("pill", {"shape": "square", "round": 50, "width": 420, "height": 110})]
SAMPLE = {"battery": {"battery": 82, "charging": True}, "music": {"title": "Your song", "artist": "Who sings it", "status": "Paused", "position": 60, "length": 180},
          "weather": {"ok": True, "place": "Your place", "icon": "🌤️", "text": "Mostly clear", "temp": "17°", "feels": "Feels 16°", "wind": "9 km/h", "humidity": "64%",
                      "uv": 3, "sun": "☀ 06:12  ☾ 20:41", "days": [{"day": d, "icon": i, "hi": h, "lo": n} for d, i, h, n in (
                          ("Today", "🌤️", "18°", "9°"), ("Thu", "🌧️", "15°", "8°"), ("Fri", "⛅", "16°", "7°"), ("Sat", "☀️", "20°", "10°"), ("Sun", "☀️", "21°", "11°"))]}}


class Listener(QObject):
    """The signals of the screen in QML."""

    def __init__(self, editor):
        super().__init__(editor)
        self.e = editor

    @pyqtSlot(str)
    def picked(self, numbers):
        self.e.pick(json.loads(numbers))

    @pyqtSlot(str)
    def changed(self, what):
        self.e.change_all({v.pop("n"): v for v in json.loads(what)})

    @pyqtSlot(str)
    def command(self, name):
        self.e.command(name)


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
    """kind: "boot", "lock" or "grub". model: boot_screen, lock_screen or grub_design, which know what is allowed."""
    CLIP = []      # what you copied, also for the other editors

    def __init__(self, page, kind, model, title, intro, design, folder):
        super().__init__(page)
        self.page, self.kind, self.model, self.proc = page, kind, model, None
        self.setWindowTitle(T(title))
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
        self.tmp = tempfile.TemporaryDirectory(prefix="devium-design-")
        self.pictures = os.path.join(self.tmp.name, "pictures")      # copies: nothing of yours changes until you save
        shutil.copytree(folder, self.pictures) if os.path.isdir(folder) else os.makedirs(self.pictures)
        self.design, self.start = design, copy.deepcopy(design)
        self.chosen, self.past, self.future, self.drawn, self.count = [], [], [], {}, 0
        self.ready = {**design_kit.templates(kind, model), **(model.ready() if kind == "lock" else model.ready(*L.accent()))}

        old = look_screens.before({"grub": "menu"}.get(kind, kind))
        if old:      # a look code put another one in its place
            self.ready = {"before": ("The one you had before", old), **self.ready}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        head = X.label(T(title), "title")
        head.setToolTip(T(intro))
        tool = lambda icon, tip, act: self.tip(X.button("", act, icon=icon), tip)
        self.back_btn, self.again_btn = tool("edit-undo", "Undo (Ctrl+Z)", lambda: self.command("undo")), tool("edit-redo", "Do it again (Ctrl+Y)", lambda: self.command("redo"))
        self.play = QCheckBox(T("Move"))
        self.play.setToolTip(T("Show the movements here"))
        self.play.setChecked(True)
        self.play.toggled.connect(lambda on: self.root.setProperty("playing", on))
        self.snap = QCheckBox(T("Snap"))
        self.snap.setToolTip(T("Things jump to the middle and to each other. Hold Alt to stop that for a moment."))
        self.snap.setChecked(True)
        self.snap.toggled.connect(lambda on: self.root.setProperty("snapping", on))
        zoom = [tool("zoom-out", "Smaller (Ctrl+-)", lambda: self.command("smaller")), tool("zoom-fit-best", "Fit (Ctrl+0)", lambda: self.command("fit")),
                tool("zoom-in", "Bigger (Ctrl++, or Ctrl and the wheel)", lambda: self.command("bigger"))]
        outer.addLayout(X.row(head, self.back_btn, self.again_btn, *zoom, self.snap, self.play))
        # the bar above the picture: what you can do with what is picked
        self.bar = QWidget()
        r = X.row(tool("edit-copy", "Another one like this (Ctrl+D)", self.twice), tool("edit-delete", "Take it away (Delete)", self.remove),
                  self.menu("Arrange", "object-order-front", [("To the front", "go-top", lambda: self.layer(1, True)), ("Forward (Ctrl+])", "go-up", lambda: self.layer(1)),
                                                              ("Backward (Ctrl+[)", "go-down", lambda: self.layer(-1)), ("To the back", "go-bottom", lambda: self.layer(-1, True))]),
                  self.menu("Align", "align-horizontal-center", [("Left", "align-horizontal-left", lambda: self.align("x", 0)), ("Middle", "align-horizontal-center", lambda: self.align("x", .5)),
                                                                 ("Right", "align-horizontal-right", lambda: self.align("x", 1)), ("Top", "align-vertical-top", lambda: self.align("y", 0)),
                                                                 ("Middle, up and down", "align-vertical-center", lambda: self.align("y", .5)), ("Bottom", "align-vertical-bottom", lambda: self.align("y", 1)),
                                                                 ("Same space between, sideways", "distribute-horizontal-equal", lambda: self.spread("x")),
                                                                 ("Same space between, up and down", "distribute-vertical-equal", lambda: self.spread("y"))]),
                  tool("object-locked", "Keep it where it is", self.pin))
        r.setContentsMargins(0, 0, 0, 0)
        self.bar.setLayout(r)
        outer.addWidget(self.bar)
        self.middle = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.stage = make_stage(kind)
        self.root = self.stage.rootObject()
        self.ear = Listener(self)
        self.root.picked.connect(self.ear.picked)
        self.root.changed.connect(self.ear.changed)
        self.root.command.connect(self.ear.command)
        self.shelf = self.make_shelf()
        self.middle.addWidget(self.shelf, 3)
        self.middle.addWidget(self.stage, 6)
        self.side = QScrollArea()
        self.side.setWidgetResizable(True)
        self.side.setFrameShape(QScrollArea.Shape.NoFrame)
        self.side.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.side.setMinimumSize(240, 130)
        self.middle.addWidget(self.side, 3)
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
        self.resize(min(1360, room.width() - 40) if room else 1280, min(820, room.height() - 60) if room else 780)
        self.show_all()
        self.pick([])

    @staticmethod
    def tip(b, text):
        b.setToolTip(T(text))
        b.setAccessibleName(T(text))
        return b

    def menu(self, name, icon, acts):
        b = X.button(T(name), lambda: None, icon=icon)
        m = QMenu(b)
        for text, i, act in acts:
            m.addAction(QIcon.fromTheme(i), T(text), act)
        b.setMenu(m)
        return b

    def extra(self):
        return []

    # ------------------------------------------------------------- the shelf: ready designs, and everything you can add
    def make_shelf(self):
        tabs = QTabWidget()
        tabs.setMinimumWidth(215)
        tabs.setStyleSheet("QTabWidget::pane { border: 1px solid palette(mid); border-radius: 8px; top: 4px; } "
                           "QTabBar::tab { padding: 6px 7px; border: none; border-radius: 8px; margin: 0 0 6px 0; background: transparent; } "
                           "QTabBar::tab:hover { background: palette(button); } QTabBar::tab:selected { background: palette(mid); }")
        tabs.tabBar().setDrawBase(False)
        tabs.setUsesScrollButtons(True)
        self.shots, self.lists = {}, {}

        def page(name, size, top=None):
            w, box = QListWidget(), QWidget()
            w.setViewMode(QListWidget.ViewMode.IconMode)
            w.setResizeMode(QListWidget.ResizeMode.Adjust)
            w.setMovement(QListWidget.Movement.Static)
            w.setIconSize(QSize(*size))
            w.setSpacing(5)
            w.setWordWrap(True)
            w.setUniformItemSizes(False)
            col = QVBoxLayout(box)
            col.setContentsMargins(2, 6, 2, 2)
            for x in top or []:
                col.addWidget(x)
            col.addWidget(w, 1)
            tabs.addTab(box, T(name))
            self.lists[name] = w
            return w

        def put(w, text, icon, act):
            it = QListWidgetItem(icon if isinstance(icon, QIcon) else QIcon.fromTheme(icon), T(text) if text else "")
            it.setData(Qt.ItemDataRole.UserRole, len(self.shots))
            self.shots[len(self.shots)] = act
            w.addItem(it)
            return it
        t = page("Designs", (124, 70))
        for key, (name, d) in self.ready.items():
            put(t, name, QIcon(design_kit.shot(self.kind, self.model, d, self.tmp.name, key)), lambda key=key: self.start_from(key))
        if "text" in self.model.KINDS:
            w = page("Words", (124, 45))
            for name, look in WORDS:
                put(w, "", self.sample("text", {"text": T(name), "colour": "#ffffff", **look}, (124, 45)), lambda name=name, look=look: self.add("text", text=T(name), **look)).setToolTip(T(name))
        w = page("Shapes", (52, 52))
        for name, look in [*LINES, *((k, {"shape": k}) for k in B.SHAPES)]:
            put(w, "", self.sample("shape", {"colour": L.accent()[0], "colour2": L.accent()[1], **look}, (52, 52)),
                lambda look=look: self.add("shape", **{"colour": L.accent()[0], "colour2": L.accent()[1], **look})).setToolTip(T(name.capitalize()))
        w = page("More", (40, 40))
        for k in self.model.KINDS:
            if k not in ("text", "shape", "password", "menu"):
                put(w, THINGS[k], ICONS.get(k, "list-add"), lambda k=k: self.add(k))
        w = page("Behind it", (124, 70), [X.button(T("A picture of yours…"), self.own_back, icon="document-open")])
        for name, look in design_kit.BACKS:
            put(w, name, QIcon(design_kit.back_shot(look, self.tmp.name)), lambda look=look: self.new_back(look))
        for w in self.lists.values():
            w.itemClicked.connect(lambda it: self.shots[it.data(Qt.ItemDataRole.UserRole)]())
        return tabs

    def sample(self, kind, look, size):
        """A small picture of a thing on the shelf."""
        from PIL import Image
        item = {"type": kind, **{k: rule[0] for k, rule in {**B.COMMON, **B.KINDS[kind]}.items()}, **look}
        try:
            im = B.draw(item, .5)[0]
        except (OSError, ValueError):
            return QIcon.fromTheme("insert-text")
        im.thumbnail((size[0] * 2 - 12, size[1] * 2 - 12), Image.LANCZOS)
        out = Image.new("RGBA", (size[0] * 2, size[1] * 2), (58, 66, 80, 255) if kind == "text" else (0, 0, 0, 0))
        out.alpha_composite(im, ((out.width - im.width) // 2, (out.height - im.height) // 2))
        self.count += 1
        f = os.path.join(self.tmp.name, f"s{self.count}.png")
        out.save(f)
        return QIcon(f)

    def new_back(self, look):
        """One of the ready backgrounds: plain colours stay colours, a pattern becomes a picture."""
        self.keep()
        self.design["back"].update(design_kit.make_back(look, self.pictures, self.kind))
        self.pick([])

    def own_back(self):
        name = self.choose()
        if name:
            self.keep()
            self.design["back"].update(kind="picture", picture=name)
            self.pick([])

    # ------------------------------------------------------------- the picture
    @property
    def n(self):
        """The one thing that is picked, or -1."""
        return self.chosen[0] if len(self.chosen) == 1 else -1

    def show_all(self):
        """Draw the design on the little screen."""
        back = self.design["back"]
        self.root.setProperty("back", {**back, "dim": back["dim"], "blur": back.get("blur", 0)})
        pic = os.path.join(self.pictures, back["picture"]) if back["picture"] else getattr(self.model, "OURS", "") if self.kind == "lock" else ""
        self.root.setProperty("picture", pic if back["kind"] == "picture" else "")
        if self.kind == "lock":
            name = os.environ.get("USER", "").title()
            self.root.setProperty("feeds", {**SAMPLE, "name": name, "folder": self.pictures, "me": lock_screen.my_picture()})
            self.root.setProperty("items", [{**i, "turns": i["type"] != "password"} for i in self.design["items"]])
        else:
            self.root.setProperty("items", [self.art(i) for i in self.design["items"]])
        self.root.setProperty("chosen", self.chosen)
        self.back_btn.setEnabled(bool(self.past))
        self.again_btn.setEnabled(bool(self.future))
        self.bar.setEnabled(bool(self.chosen))

    def art(self, item):
        """The same pictures the real screen gets, drawn again only when something about them changed."""
        look = {k: v for k, v in item.items() if k not in ("x", "y", "opacity", "turn", "fixed")}
        look["motion"] = look.get("motion") == "spin"
        key = json.dumps(look, sort_keys=True)
        if key not in self.drawn:
            files, size = [], (1, 1)
            try:
                for n, im in enumerate(self.model.draw({**item, "turn": 0}, 1.0, self.pictures)):
                    self.count += 1
                    f = os.path.join(self.tmp.name, f"{self.count}.png")
                    im.save(f, compress_level=1)
                    files.append("file://" + f)
                    size = im.size if n == 0 else size
            except (OSError, ValueError) as e:
                self.note.setText(T("That picture can't be used:") + f" {e}")
            self.drawn[key] = {"files": files, "w": size[0], "h": size[1]}
        return {**item, **self.drawn[key], "turns": item["type"] in ("logo", "picture", "text", "shape") and item.get("motion") != "spin"}

    # ------------------------------------------------------------- changing it
    def command(self, name):
        zoom = {"bigger": 1.25, "smaller": .8}
        if name in zoom or name == "fit":
            self.root.setProperty("zoom", max(.4, min(6, self.root.property("zoom") * zoom[name])) if name in zoom else 1)
            if self.root.property("zoom") <= 1:
                self.root.setProperty("panX", 0)
                self.root.setProperty("panY", 0)
            return
        {"undo": lambda: self.step(self.past, self.future), "redo": lambda: self.step(self.future, self.past), "copy": self.copy, "cut": lambda: (self.copy(), self.remove()),
         "paste": self.paste, "twice": self.twice, "remove": self.remove, "all": lambda: self.pick(list(range(len(self.design["items"])))),
         "front": lambda: self.layer(1), "behind": lambda: self.layer(-1), "edit": self.edit}[name]()

    def keep(self, what=None):
        """Remember how it was. Moving one slider is one step, not a hundred."""
        if what is None or what != getattr(self, "last", None):
            self.past = self.past[-100:] + [copy.deepcopy(self.design)]
        self.future, self.last = [], what

    def step(self, a, b):
        if a:
            b.append(copy.deepcopy(self.design))
            self.design, self.last = a.pop(), None
            self.pick([n for n in self.chosen if n < len(self.design["items"])])

    def right(self, item, new):
        """The changes, but only as far as they are allowed."""
        rules = {**self.model.COMMON, **self.model.KINDS[item["type"]]}
        return {k: B.clean_value(v, rules[k]) for k, v in new.items() if k in rules}

    def change(self, n, **new):
        self.keep((n, *new))
        if n >= 0:
            self.design["items"][n].update(self.right(self.design["items"][n], new))
        else:
            self.design["back"].update(new)
        self.show_all()

    def change_all(self, what):
        """{number: {setting: value}}: what you did on the screen itself."""
        if not what:
            return
        self.keep()
        for n, new in what.items():
            self.design["items"][n].update(self.right(self.design["items"][n], new))
        self.show_all()
        QTimer.singleShot(0, self.fill)

    def pick(self, numbers):
        self.chosen = [n for n in dict.fromkeys(numbers) if 0 <= n < len(self.design["items"])]
        self.last = None
        self.show_all()
        QTimer.singleShot(0, self.fill)      # not while the click is still going on

    def start_from(self, key):
        self.keep()
        d = copy.deepcopy(self.ready[key][1])
        if d.get("make"):
            d["back"].update(design_kit.make_back(d["make"], self.pictures, self.kind))
        self.design = self.model.clean(d)
        if key != "before":
            design_kit.fit(self.design, self.root.property("shape"))
        self.pick([])

    def add(self, kind, **look):
        new = {"type": kind, **look}
        if kind == "picture":
            name = self.choose()
            if not name:
                return
            new["picture"] = name
        a, b = L.accent()
        if self.kind != "lock" and kind in ("logo", "bar", "ring", "dots"):
            new.update(colour=a, colour2=b)
        # not right on top of the last one
        new.update(x=.5, y=.5)
        while any(abs(i["x"] - new["x"]) < .01 and abs(i["y"] - new["y"]) < .01 for i in self.design["items"]) and new["y"] < .9:
            new["y"] += .04
        self.more([new])

    def more(self, new):
        """Put these on the screen too, right below the password box, which always stays."""
        room = self.model.MOST - len(self.design["items"])
        made = [i for i in self.model.clean({"back": {}, "items": new})["items"] if i["type"] not in ("password", "menu")][:max(0, room)]
        if not made:
            self.note.setText(T("The screen is full: take something away first.") if room <= 0 else "")
            return
        self.keep()
        at = len(self.design["items"])
        self.design["items"] += made
        self.pick(list(range(at, at + len(made))))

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
        items = self.design["items"]
        gone = [n for n in self.chosen if items[n]["type"] not in ("password", "menu")]
        if gone:
            self.keep()
            self.design["items"] = [i for n, i in enumerate(items) if n not in gone]
            self.pick([])
        elif self.chosen:
            self.note.setText(T("This one has to stay, but you can put it anywhere and change how it looks."))

    def copy(self):
        if self.chosen:
            Editor.CLIP = [(copy.deepcopy(self.design["items"][n]), self.pictures, self.kind) for n in sorted(self.chosen)]

    def paste(self):
        new = []
        for item, folder, _kind in Editor.CLIP:
            if item["type"] not in self.model.KINDS:
                continue
            if item.get("picture"):
                try:
                    shutil.copyfile(os.path.join(folder, item["picture"]), os.path.join(self.pictures, item["picture"]))
                except shutil.SameFileError:
                    pass
                except OSError:
                    continue
            new.append({**item, "x": min(1, item["x"] + .02), "y": min(1, item["y"] + .03), "fixed": False})
        if new:
            self.more(new)

    def twice(self):
        had, _x = Editor.CLIP, self.copy()
        self.paste()
        Editor.CLIP = had

    def layer(self, by, end=False):
        items, mine = self.design["items"], sorted(self.chosen)
        if not mine:
            return
        self.keep()
        picked, rest = [items[n] for n in mine], [i for n, i in enumerate(items) if n not in mine]
        at = (len(rest) if by > 0 else 0) if end else max(0, min(len(rest), mine[0] + by if by < 0 else mine[-1] + 1 - (len(mine) - 1)))
        self.design["items"] = rest[:at] + picked + rest[at:]
        self.pick(list(range(at, at + len(picked))))

    def box(self, n):
        """How wide and high a thing is, as a part of the screen."""
        q = QMetaObject.invokeMethod(self.root, "sizeOf", Q_RETURN_ARG("QVariant"), Q_ARG("QVariant", n))
        q = q.toVariant() if hasattr(q, "toVariant") else q
        return float(q[0]), float(q[1])

    def align(self, key, to):
        """One thing: to the screen. Several: to each other."""
        items, k = self.design["items"], 0 if key == "x" else 1
        free = [n for n in self.chosen if not items[n]["fixed"]]
        if not free:
            return
        size = {n: self.box(n)[k] for n in free}
        low, high = (0, 1) if len(free) == 1 else (min(items[n][key] - size[n] / 2 for n in free), max(items[n][key] + size[n] / 2 for n in free))
        self.change_all({n: {key: low + size[n] / 2 + (high - low - size[n]) * to} for n in free})

    def spread(self, key):
        items, k = self.design["items"], 0 if key == "x" else 1
        row = sorted((n for n in self.chosen if not items[n]["fixed"]), key=lambda n: items[n][key])
        if len(row) < 3:
            self.note.setText(T("Pick three things or more for this: hold Shift and click them."))
            return
        size = [self.box(n)[k] for n in row]
        start, end = items[row[0]][key] - size[0] / 2, items[row[-1]][key] + size[-1] / 2
        gap, new = (end - start - sum(size)) / (len(row) - 1), {}
        for n, s in zip(row, size):
            new[n] = {key: start + s / 2}
            start += s + gap
        self.change_all(new)

    def pin(self):
        if self.chosen:
            on = not all(self.design["items"][n]["fixed"] for n in self.chosen)
            self.change_all({n: {"fixed": on} for n in self.chosen})
            self.note.setText(T("It stays where it is now. Press the lock again to move it.") if on else "")

    def edit(self):
        """A double click: straight to what you most likely want to change."""
        i = self.design["items"][self.n] if self.n >= 0 else {}
        if i.get("type") == "picture":
            name = self.choose()
            if name:
                self.change(self.n, picture=name)
        elif i.get("type") == "text":
            QTimer.singleShot(30, lambda: self.words and (self.words.setFocus(), self.words.selectAll()))

    # ------------------------------------------------------------- what you can change
    GROUPS = (("Look", ("look", "face", "shape", "picture", "text", "font", "size", "letters", "bold", "italic", "caps", "align", "width", "height", "thick", "row", "gap", "round", "count", "dot")),
              ("Colours", ("kind", "tint", "colour", "colour2", "way", "top", "bottom", "rail", "ink", "ink2", "paper", "see", "pick", "pick2", "dim", "blur")),
              ("Extras", ("line", "line_colour", "edge", "edge_colour", "space", "glow", "shadow", "flip", "opacity", "turn", "motion", "from")))

    def fill(self):
        """The panel next to the screen: the list, and every setting of what you picked."""
        import tools_studio as S
        inner, self.words = QWidget(), None
        col = QVBoxLayout(inner)
        col.setContentsMargins(4, 0, 8, 0)
        which = QComboBox()
        which.addItem(T("The background"), -1)
        for n, i in enumerate(self.design["items"]):
            which.addItem(T(THINGS[i["type"]]) + (f": {i['text'][:24]}".replace("\n", " ") if i["type"] == "text" else f": {T(B.SHAPE_NAMES[i['shape']])}" if i["type"] == "shape" else ""), n)
        if len(self.chosen) > 1:
            which.addItem(T("{n} things").format(n=len(self.chosen)), -2)
            which.setCurrentIndex(which.count() - 1)
        else:
            which.setCurrentIndex(self.n + 1)
        which.activated.connect(lambda i: which.itemData(i) != -2 and self.pick([which.itemData(i)]))
        which.setMinimumWidth(80)
        which.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        col.addWidget(which)
        if len(self.chosen) > 1:
            col.addWidget(X.label(T("Move them together, or use Align and Arrange above. What they all have can be changed here."), "subtitle"))
            mine = [self.design["items"][n] for n in self.chosen]
            rules = {k: r for k, r in {**self.model.KINDS[mine[0]["type"]], **self.model.COMMON}.items() if all(k in i for i in mine) and k not in ("text", "picture")}
            now = mine[0]
        else:
            now = self.design["items"][self.n] if self.n >= 0 else self.design["back"]
            rules = {**self.model.KINDS[now["type"]], **self.model.COMMON} if self.n >= 0 else self.model.BACK
        shown = [k for k in rules if k not in ("x", "y", "fixed") and self.useful(now, k)]
        known = {k for _name, keys in self.GROUPS for k in keys}
        for title, keys in (*self.GROUPS, ("Parts", [k for k in shown if k not in known])):
            keys = [k for k in keys if k in shown]
            if not keys:
                continue
            col.addWidget(X.label(T(title), "h2"))
            w = QWidget()
            g = QGridLayout(w)
            g.setContentsMargins(0, 0, 0, 4)
            g.setColumnStretch(1, 1)
            for key in keys:
                field, row = self.field(S, key, rules[key], now), g.rowCount()
                if isinstance(field, QCheckBox) or key == "text" and now.get("type") == "text":
                    g.addWidget(field, row, 0, 1, 2)
                else:
                    name = QLabel(T(NAMES.get(key, "Picture")))
                    name.setWordWrap(True)
                    g.addWidget(name, row, 0)
                    g.addWidget(field, row, 1)
            col.addWidget(w)
        say = {"weather": "Anyone who walks past can see this while your computer is locked.", "music": "Anyone who walks past can see this while your computer is locked.",
               "password": "It is KDE's own password box, so it is as safe as before. This only changes where it is and how it looks. Move the mouse on the lock screen to see it."
               if self.kind == "lock" else "You only see this if your disk is encrypted.",
               "menu": "Your own systems are in the real list. The names here are only an example."}.get(now.get("type"), "")
        if self.kind == "lock" and now.get("type") == "text":
            say = "You can write {time}, {date}, {day}, {name} and {battery}: the real ones come in their place."
        if self.kind == "boot" and now.get("type") in ("bar", "percent"):
            say = "It fills while your computer starts."
        if self.n < 0 and not self.chosen:
            say = "Click something to change it. Drag its corners to make it bigger, and the round arrow to turn it. Hold Shift to pick more than one."
        if say:
            col.addWidget(X.label(T(say), "subtitle"))
        col.addStretch(1)
        self.side.setWidget(inner)

    def useful(self, now, key):
        """Not every setting does something all the time."""
        kind = now.get("type")
        if kind is None:
            return key == "kind" or (key in ("top", "bottom")) == (now["kind"] == "colour")
        if key == "turn":
            return kind in ("logo", "picture", "text", "shape") or self.kind == "lock" and kind != "password"
        if key == "motion":
            return kind not in ("password", "percent", "menu", "count") and self.kind != "grub"
        if kind == "password" and self.kind == "lock" and now["look"] == "kde":
            return key == "look"
        if key == "line_colour":
            return now["line"] > 0
        if key == "edge_colour":
            return now["edge"] > 0
        if key == "round" and kind == "shape":
            return now["shape"] == "square"
        if key == "way":
            return now["colour"] != now["colour2"]
        if key == "align" and kind == "text":
            return "\n" in now["text"]
        if kind == "logo" and key == "colour":
            return now["tint"]
        if kind in ("weather", "battery") and key in (*lock_screen.LETTERS,):
            return now["look"] == "small"
        if kind == "clock" and now["face"] == "hands" and key in ("twelve", "font", "bold", "shadow", "italic", "caps", "space", "edge", "glow"):
            return False
        if kind == "clock" and now["face"] == "flip" and key in ("shadow", "caps", "edge", "glow", "space"):
            return False
        return not (kind == "clock" and (now["face"], key) in (("thin", "bold"), ("stacked", "seconds"), ("words", "seconds"), ("words", "twelve")))

    def field(self, S, key, rule, now):
        first, where = rule[0], list(self.chosen)
        redraw = key in ("kind", "tint", "look", "face", "shape", "line", "edge", "colour", "colour2")

        def put(v):
            was = self.useful_now(now)
            if len(where) > 1:
                self.keep((tuple(where), key))
                for n in where:
                    self.design["items"][n].update(self.right(self.design["items"][n], {key: v}))
                self.show_all()
            else:
                self.change(where[0] if where else -1, **{key: v})
            if redraw and was != self.useful_now(now):
                QTimer.singleShot(0, self.fill)
        if key == "picture":
            b = X.button(T("Choose…"), lambda: (lambda name: name and put(name))(self.choose()), icon="document-open")
            if where or self.kind != "lock":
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
            s, holder = S.slider(rule[1], rule[2], int(now[key]), " %" if key in PERCENT else "°" if key == "turn" else "")
            s.setMinimumWidth(70)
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
            for i, f in enumerate(names):
                box.setItemData(i, QFont(f, 12), Qt.ItemDataRole.FontRole)      # every name in its own letters
            box.setMinimumWidth(80)
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            box.setCurrentIndex(max(0, box.findText(now[key])))
            box.activated.connect(lambda _i: put(box.currentText()))
            return box
        if key == "text" and now.get("type") == "text":
            self.words = area = QPlainTextEdit(now[key])
            area.setMaximumHeight(84)
            area.setAccessibleName(T("Words"))
            area.textChanged.connect(lambda: put(B.clean_text({"type": "text", "text": area.toPlainText()})["text"]))
            return area
        line = QLineEdit(now[key])
        line.setMaxLength(80)
        line.textEdited.connect(put)
        return line

    def useful_now(self, now):
        rules = self.model.KINDS[now["type"]] if now.get("type") else self.model.BACK
        return [k for k in rules if self.useful(now, k)]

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
        tall = self.width() < 860      # next to other windows: the parts go below each other
        self.shelf.setMaximumHeight(210 if tall else 16777215)
        self.side.setMaximumHeight(260 if tall else 16777215)
        self.middle.setDirection(QBoxLayout.Direction.TopToBottom if tall else QBoxLayout.Direction.LeftToRight)


def use_boot(w):
    """Put the boot screen you saved into the boot files (asks for your password)."""
    with open(os.path.join(Boot.FOLDER, "screen"), "w") as f:
        f.write(str(int(w.screen().size().height() * w.screen().devicePixelRatio())))
    X.root(w, T("Boot screen"), "boot-style", "design", Boot.FOLDER)


def use_menu(w):
    """The same for the boot menu."""
    size = w.screen().size() * w.screen().devicePixelRatio()
    X.RunDialog(w, T("Boot menu"), "devium-grub-theme", ["use", f"--size={size.width()}x{size.height()}", "mine"]).exec()


class Boot(Editor):
    FOLDER = os.path.join(L.CONFIG, "boot-screen")

    def __init__(self, page):
        try:
            design = boot_screen.clean(json.load(open(os.path.join(self.FOLDER, "design.json"))))
        except (OSError, ValueError):
            design = copy.deepcopy(boot_screen.ready(*L.accent())["breathe"][1])
        super().__init__(page, "boot", boot_screen, "Boot screen", "What you see while the computer starts. Start from a design or from nothing, and change everything.", design, self.FOLDER)
        self.note.setText(T("Saving asks for your password and takes about a minute. If anything fails, the boot screen you have now stays."))

    def save(self):
        design, used = self.write(self.FOLDER)
        self.put_pictures(used, self.FOLDER)
        with open(os.path.join(self.FOLDER, "design.json"), "w") as f:
            json.dump(design, f, indent=1)
        self.start = copy.deepcopy(self.design)
        use_boot(self)

    def normal(self):
        X.root(self, T("Boot screen"), "boot-style", "devium")


class Lock(Editor):
    def __init__(self, page):
        design = lock_screen.saved() or copy.deepcopy(lock_screen.ready()["big"][1])
        super().__init__(page, "lock", lock_screen, "Lock screen", "What you see while your computer is locked. Start from a design or from nothing, and change everything, "
                         "the password box too.",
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


class Menu(Editor):
    FOLDER = os.path.join(L.CONFIG, "boot-menu")

    def __init__(self, page):
        try:
            design = grub_design.clean(json.load(open(os.path.join(self.FOLDER, "design.json"))))
        except (OSError, ValueError):
            design = copy.deepcopy(grub_design.ready(*L.accent())["plain"][1])
        super().__init__(page, "grub", grub_design, "Boot menu", "The list where you pick Devium or Windows when the computer starts. Start from a design or from nothing, and change "
                         "everything.", design, self.FOLDER)
        self.note.setText(T("Saving asks for your password. If anything fails, the boot menu you have now stays."))

    def save(self):
        design, used = self.write(self.FOLDER)
        self.put_pictures(used, self.FOLDER)
        with open(os.path.join(self.FOLDER, "design.json"), "w") as f:
            json.dump(design, f, indent=1)
        self.start = copy.deepcopy(self.design)
        use_menu(self)

    def normal(self):
        X.root(self, T("Boot menu"), "grub-theme", "off")
