#!/usr/bin/env python3
"""devium-keys: every keybind on this computer (Meta+K). Search them, click one to change it, add your own for an app or a command.

KDE: the global shortcuts service. Xfce: its keyboard settings. Both keep the change by themselves.
"""
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt6.QtCore import QKeyCombination, Qt, QTimer, pyqtSignal      # noqa: E402
from PyQt6.QtGui import QIcon, QKeySequence      # noqa: E402
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QCompleter, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMenu,      # noqa: E402
                             QMessageBox, QPushButton, QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

import devium_ui as ui      # noqa: E402
import spotlight_keys as K      # noqa: E402

try:
    from devium_i18n import T
except ImportError:
    def T(s):
        return s

APPS = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "applications")
OWN = "net.local.devium-"      # commands you gave a keybind (KDE keeps those as small app files)
CHANNEL = "xfce4-keyboard-shortcuts"


def shown(n):
    """A KDE key number as words: Meta+K."""
    return QKeySequence(QKeyCombination.fromCombined(n)).toString() if n else ""


class Bind:
    """One keybind. keys: KDE numbers, or Xfce texts like <Super>k."""

    def __init__(self, group, name, keys, usual, ident, words=""):
        self.group, self.name, self.keys, self.usual, self.ident, self.words = group, name, [k for k in keys if k], [k for k in usual if k], ident, words

    def text(self):
        return [shown(k) if isinstance(k, int) else K.xfce_keys(k) for k in self.keys]


class KDE:
    """org.kde.kglobalaccel."""
    CALL = ("busctl", "--user", "--json=short", "call", "org.kde.kglobalaccel")
    MAIN = ("/kglobalaccel", "org.kde.KGlobalAccel")
    adds = True

    def call(self, *args):
        r = subprocess.run([*self.CALL, *[str(a) for a in args]], capture_output=True, text=True, timeout=6)
        if r.returncode:
            raise OSError(r.stderr.strip() or "KDE's shortcuts service didn't answer")
        return json.loads(r.stdout)["data"] if r.stdout.strip() else None

    def load(self):
        out, tiling = [], K.tiling_on()
        for path in self.call(*self.MAIN, "allComponents")[0]:
            try:
                rows = self.call(path, "org.kde.kglobalaccel.Component", "allShortcutInfos")[0]
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
            for unique, name, comp, comp_name, _ctx, _ctxname, keys, usual in rows:
                if unique.startswith("DeviumTiling") and not tiling:
                    continue
                name = name or unique
                group = comp_name or comp
                if unique == "_launch":
                    name, group = comp_name or comp, T("Open an app")
                if comp.startswith(OWN):
                    group = T("Yours")
                elif comp.startswith("devium-") or unique.startswith("Devium"):
                    group = "Devium"
                    name = name.replace("Devium Tiling: ", "Tiling: ")
                elif comp == "kwin":
                    group = T("Windows and desktops")
                out.append(Bind(group, name, keys, usual, (comp, unique, comp_name or comp, name), f"{comp} {unique}"))
        return out

    def set(self, bind, keys):
        flat = []
        for k in keys:
            flat += [4, k, 0, 0, 0]
        self.call(*self.MAIN, "setForeignShortcutKeys", "asa(ai)", 4, *bind.ident, len(keys), *flat)
        bind.keys = list(keys)

    def pressed(self, e):
        """The number KDE uses for what was pressed. 0: not a keybind yet."""
        key, mods = e.key(), e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if key in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R,
                   Qt.Key.Key_CapsLock, Qt.Key.Key_NumLock, Qt.Key.Key_unknown, 0):
            return 0
        if key == Qt.Key.Key_Backtab:
            key = Qt.Key.Key_Tab
        elif mods & Qt.KeyboardModifier.ShiftModifier and 0x20 < key < 0x100 and not chr(key).isalpha():
            mods &= ~Qt.KeyboardModifier.ShiftModifier      # Shift is already in the sign itself, like ! or ?
        return QKeyCombination(mods, Qt.Key(key)).toCombined()

    def block(self, on):
        """While you press new keys, the old ones do nothing."""
        try:
            self.call(*self.MAIN, "blockGlobalShortcuts", "b", "true" if on else "false")
        except (OSError, ValueError, subprocess.SubprocessError):
            pass

    def add(self, name, key, app="", command=""):
        """A keybind that opens an app (its .desktop file) or runs a command."""
        if app:
            ident = os.path.basename(app)
        else:
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "command"
            ident, n = f"{OWN}{slug}.desktop", 2
            while os.path.exists(os.path.join(APPS, ident)):
                ident, n = f"{OWN}{slug}-{n}.desktop", n + 1
            os.makedirs(APPS, exist_ok=True)
            run = "sh -c " + '"' + re.sub(r'(["`$\\])', r"\\\1", command).replace("\\", "\\\\").replace("%", "%%") + '"'
            with open(os.path.join(APPS, ident), "w") as f:
                f.write(f"[Desktop Entry]\nType=Application\nName={name}\nExec={run}\nIcon=system-run\nNoDisplay=true\nStartupNotify=false\n"
                        f"X-KDE-GlobalAccel-CommandShortcut=true\n")
            shutil.which("kbuildsycoca6") and subprocess.run(["kbuildsycoca6"], capture_output=True)
        return self.launcher(ident, name, key, T("Open an app") if app else T("Yours"))

    def launcher(self, ident, name, key, group):
        """Let KDE read this app file (a pretend shortcut makes it do that), then give it the keys, next to the ones it has."""
        self.call(*self.MAIN, "doRegister", "as", 4, ident, "", name, "")
        self.call(*self.MAIN, "unregister", "ss", ident, "")
        path = self.call(*self.MAIN, "getComponent", "s", ident)[0]
        has = next((r[6] for r in self.call(path, "org.kde.kglobalaccel.Component", "allShortcutInfos")[0] if r[0] == "_launch"), [])
        b = Bind(group, name, has, [], (ident, "_launch", name, name))
        self.set(b, [k for k in b.keys if k != key] + [key])
        return b

    def forget(self, bind):
        self.set(bind, [])
        if bind.ident[0].startswith(OWN):
            self.call(*self.MAIN, "unregister", "ss", bind.ident[0], "_launch")
            path = os.path.join(APPS, os.path.basename(bind.ident[0]))
            os.path.exists(path) and os.unlink(path)


class Xfce:
    adds = True

    def q(self, *args):
        return subprocess.run(["xfconf-query", "-c", CHANNEL, *args], capture_output=True, text=True, timeout=6)

    def load(self):
        found = {}
        for line in self.q("-l", "-v").stdout.splitlines():
            m = re.match(r"^/(commands|xfwm4)/(custom|default)/(\S+)\s+(.+)$", line)
            if m and "/" not in m[3] and m[3] != "override":
                found.setdefault((m[1], m[2]), {}).setdefault(m[4].strip(), []).append(m[3])
        out = []
        for part in ("commands", "xfwm4"):
            now, usual = found.get((part, "custom")) or found.get((part, "default")) or {}, found.get((part, "default"), {})
            for what in dict.fromkeys([*now, *usual]):
                if part == "commands":
                    group, name = ("Devium" if "devium" in what else T("Open an app")), K.RUNS.get(what, what)
                else:
                    group, name = T("Windows and desktops"), re.sub(r"_key$", "", what).replace("_", " ").capitalize()
                out.append(Bind(group, name, now.get(what, []), usual.get(what, []), (part, what), what))
        return out

    def own_list(self, part):
        """Xfce uses its default list until there is one of your own: start that with everything in it."""
        if self.q("-p", f"/{part}/custom/override").stdout.strip() != "true":
            for line in self.q("-l", "-v", "-p", f"/{part}/default").stdout.splitlines():
                m = re.match(r"^/\w+/default/(\S+)\s+(.+)$", line)
                if m and "/" not in m[1] and self.q("-p", f"/{part}/custom/{m[1]}").returncode:
                    self.q("-p", f"/{part}/custom/{m[1]}", "-n", "-t", "string", "-s", m[2].strip())
            self.q("-p", f"/{part}/custom/override", "-n", "-t", "bool", "-s", "true")

    def set(self, bind, keys):
        part, what = bind.ident
        self.own_list(part)
        for k in bind.keys:
            if k not in keys:
                self.q("-p", f"/{part}/custom/{k}", "-r")
        for k in keys:
            r = self.q("-p", f"/{part}/custom/{k}", "-n", "-t", "string", "-s", what)
            if r.returncode:
                raise OSError(r.stderr.strip())
        bind.keys = list(keys)

    def pressed(self, e):
        key, mods = e.key(), e.modifiers()
        if key in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_AltGr, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R,
                   Qt.Key.Key_CapsLock, Qt.Key.Key_NumLock, 0):
            return ""
        try:
            x = ctypes.CDLL("libX11.so.6")
            x.XKeysymToString.restype, x.XKeysymToString.argtypes = ctypes.c_char_p, [ctypes.c_ulong]
            name = (x.XKeysymToString(e.nativeVirtualKey()) or b"").decode()
        except OSError:
            name = ""
        name = name or (chr(key).lower() if 0x20 < key < 0x100 else "")
        if not name:
            return ""
        M = Qt.KeyboardModifier
        return "".join(t for m, t in ((M.ShiftModifier, "<Shift>"), (M.ControlModifier, "<Primary>"), (M.AltModifier, "<Alt>"), (M.MetaModifier, "<Super>"))
                       if mods & m) + (name.lower() if len(name) == 1 else name)

    def block(self, _on):
        pass      # the window takes the whole keyboard instead

    def add(self, name, key, app="", command=""):
        what = f"gtk-launch {os.path.basename(app)[:-8]}" if app else command
        b = next((x for x in self.load() if x.ident == ("commands", what)), None) or Bind(T("Open an app"), name, [], [], ("commands", what))
        self.set(b, [k for k in b.keys if k != key] + [key])
        return b

    def forget(self, bind):
        self.set(bind, [])


def desktop():
    desk = os.environ.get("XDG_CURRENT_DESKTOP", "")
    if "KDE" in desk and shutil.which("busctl"):
        return KDE()
    return Xfce() if "XFCE" in desk and shutil.which("xfconf-query") else None


def too_simple(key):
    """A letter alone, or Shift and a letter, would stop you from typing it."""
    text = shown(key) if isinstance(key, int) else K.xfce_keys(key)
    mods = set(text.split("+")[:-1])
    last = text.split("+")[-1]
    return not (mods - {"Shift"}) and (len(last) <= 1 or last in ("Space", "Return", "Enter", "Tab", "Backspace", "Del", "Delete", "Esc", "Escape",
                                                                "Up", "Down", "Left", "Right", "Home", "End", "Backtab"))


def in_apps():
    """The apps in the menu: [(name, .desktop file)]."""
    out = {}
    for d in [APPS, *(os.path.join(x, "applications") for x in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")),
              "/var/lib/flatpak/exports/share/applications"]:
        for f in glob.glob(os.path.join(d, "*.desktop")):
            try:
                with open(f, encoding="utf-8", errors="replace") as h:
                    main = h.read(20000).split("\n[", 1)[0]
            except OSError:
                continue
            name = re.search(r"^Name=(.+)$", main, re.M)
            if name and os.path.basename(f) not in out and not re.search(r"^(NoDisplay|Hidden)=true", main, re.M):
                out[os.path.basename(f)] = (name[1].strip(), f)
    return sorted(out.values(), key=lambda a: a[0].lower())


# ---------------------------------------------------------------------------- windows
class Press(QDialog):
    """'Press the new keys.'"""

    def __init__(self, parent, desk, title):
        super().__init__(parent)
        self.desk, self.key = desk, None
        self.setWindowTitle(T("New keys"))
        self.setMinimumWidth(400)
        col = QVBoxLayout(self)
        col.setContentsMargins(24, 22, 24, 18)
        col.addWidget(self.label(title, "h2"))
        self.now = self.label(T("Press the new keys now, for example Meta+J"), "subtitle")
        col.addWidget(self.now)
        stop = QPushButton(T("Cancel"))
        stop.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        stop.clicked.connect(self.reject)
        col.addWidget(stop, alignment=Qt.AlignmentFlag.AlignRight)

    def label(self, text, name):
        x = QLabel(text)
        x.setObjectName(name)
        x.setWordWrap(True)
        return x

    def showEvent(self, e):
        super().showEvent(e)
        self.desk.block(True)
        QTimer.singleShot(50, self.grabKeyboard)

    def done(self, r):
        self.releaseKeyboard()
        self.desk.block(False)
        super().done(r)

    def event(self, e):
        if e.type() == e.Type.ShortcutOverride:      # Tab, Esc and friends come to us too
            e.accept()
            return True
        if e.type() == e.Type.KeyPress:
            self.keyPressEvent(e)
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and not e.modifiers():
            return self.reject()
        key = self.desk.pressed(e)
        if not key:
            return
        if too_simple(key):
            self.now.setText(T("That key alone is for typing. Hold Meta, Ctrl or Alt with it."))
            return
        self.key = key
        self.accept()


class Row(QFrame):
    change = pyqtSignal(object)
    more = pyqtSignal(object, object)

    def __init__(self, bind, usual_label):
        super().__init__()
        self.bind = bind
        self.setObjectName("bindrow")
        r = QHBoxLayout(self)
        r.setContentsMargins(12, 5, 6, 5)
        name = QLabel(bind.name)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setToolTip(f"{bind.name} ({bind.group})")
        name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)      # a long name gives way, not the keys
        r.addWidget(name, 1)
        if sorted(map(str, bind.keys)) != sorted(map(str, bind.usual)) and bind.usual:
            changed = QLabel(usual_label)
            changed.setObjectName("subtitle")
            r.addWidget(changed)
        b = QPushButton("   ".join(bind.text()) or T("Add keys"))
        b.setObjectName("keys" if bind.keys else "nokeys")
        b.setToolTip(T("Click to change it"))
        b.setAccessibleName(f"{bind.name}: {', '.join(bind.text()) or T('no keys')}")
        b.clicked.connect(lambda: self.change.emit(self.bind))
        r.addWidget(b)
        m = QToolButton()
        m.setText("⋯")
        m.setAccessibleName(T("More"))
        m.clicked.connect(lambda: self.more.emit(self.bind, m))
        r.addWidget(m)


class Add(QDialog):
    """A keybind of your own."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(T("Add a keybind"))
        self.setMinimumWidth(460)
        col = QVBoxLayout(self)
        col.setContentsMargins(22, 20, 22, 18)
        t = QLabel(T("What should it open?"))
        t.setObjectName("h2")
        col.addWidget(t)
        self.app = QComboBox()
        self.app.setEditable(True)
        self.app.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.apps = in_apps()
        self.app.addItems([n for n, _f in self.apps])
        self.app.setCurrentIndex(-1)
        self.app.lineEdit().setPlaceholderText(T("An app: type its name"))
        self.app.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.app.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.command = QLineEdit()
        self.command.setPlaceholderText(T("Or a command, for example: konsole -e nurse"))
        col.addWidget(self.app)
        col.addWidget(self.command)
        self.go = QPushButton(T("Next: press the keys"))
        self.go.setObjectName("primary")
        self.go.clicked.connect(self.accept)
        self.go.setEnabled(False)
        self.app.currentTextChanged.connect(self.check)
        self.command.textChanged.connect(self.check)
        stop = QPushButton(T("Cancel"))
        stop.clicked.connect(self.reject)
        r = QHBoxLayout()
        r.addStretch(1)
        r.addWidget(stop)
        r.addWidget(self.go)
        col.addLayout(r)

    def picked(self):
        text = self.app.currentText().strip().lower()
        return next((a for a in self.apps if a[0].lower() == text), None)

    def check(self, _t=""):
        self.go.setEnabled(bool(self.picked() or self.command.text().strip()))


class Keys(QWidget):
    def __init__(self, desk):
        super().__init__()
        self.desk, self.binds = desk, []
        self.setWindowTitle(T("Keybinds"))
        self.setWindowIcon(ui.app_icon())
        self.resize(720, 680)
        self.setStyleSheet(f"""
            QFrame#bindrow {{ border-radius: 9px; }}
            QFrame#bindrow:hover {{ background: palette(alternate-base); }}
            QPushButton#keys {{ font-weight: 600; border: 1px solid palette(mid); padding: 4px 12px; }}
            QPushButton#nokeys {{ color: palette(mid); border: 1px dashed palette(mid); padding: 4px 12px; }}
            QPushButton#keys:hover, QPushButton#nokeys:hover {{ border: 1px solid {ui.ACCENT_LINE}; }}
            QToolButton {{ border: none; padding: 4px 8px; border-radius: 8px; }}
            QToolButton:hover {{ background: palette(mid); }}""")
        col = QVBoxLayout(self)
        col.setContentsMargins(20, 18, 20, 14)
        top = QHBoxLayout()
        t = QLabel(T("Keybinds"))
        t.setObjectName("title")
        top.addWidget(t, 1)
        plus = QPushButton(T("Add a keybind"))
        plus.setObjectName("primary")
        plus.setIcon(QIcon.fromTheme("list-add"))
        plus.setVisible(bool(desk))
        plus.clicked.connect(self.add)
        top.addWidget(plus)
        col.addLayout(top)
        self.find = QLineEdit()
        self.find.setPlaceholderText(T("Search: screenshot, lock, Meta+T…"))
        self.find.setClearButtonEnabled(True)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.show_them)
        self.find.textChanged.connect(lambda: self.timer.start(120))
        col.addWidget(self.find)
        self.all = QCheckBox(T("Show the ones without keys too"))
        self.all.toggled.connect(self.show_them)
        col.addWidget(self.all)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        col.addWidget(self.area, 1)
        self.note = QLabel()
        self.note.setObjectName("subtitle")
        self.note.setWordWrap(True)
        col.addWidget(self.note)
        self.load()

    def load(self):
        try:
            self.binds = self.desk.load() if self.desk else []
            self.note.setText(T("Click the keys to change them. Meta (or Super) is the Windows key, or Command on a Mac."))
        except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
            self.note.setText(T("The keybinds could not be read. Log out and in, then try again."))
        self.show_them()

    def wanted(self):
        text = self.find.text().strip().lower()
        if not text:
            return [b for b in self.binds if b.keys or self.all.isChecked() or b.group == T("Yours")]
        if "+" in text:
            want = set(text.replace("super", "meta").replace("win+", "meta+").split("+")) - {""}
            return [b for b in self.binds if any(want <= set(k.lower().replace("super", "meta").split("+")) for k in b.text())]
        words = [K.fix_typo(w) for w in re.findall(r"\w+", text) if w not in K.FILLER] or re.findall(r"\w+", text)
        good = []
        for n, b in enumerate(self.binds):
            title, more = K.split(b.name), K.split(b.words + " " + b.group) + [p.lower() for k in b.text() for p in k.split("+")]
            points = [max(K.fits(w, title), K.fits(w, more) * .6) for w in words]
            if all(points):
                good.append((-sum(points) - (.8 if b.keys else 0), n, b))
        return [b for _s, _n, b in sorted(good, key=lambda x: x[:2])]

    def show_them(self, _=None):
        here, searching = self.wanted(), bool(self.find.text().strip())
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 0, 8, 0)
        col.setSpacing(1)
        order = {T("Yours"): 0, "Devium": 1, T("Open an app"): 2, T("Windows and desktops"): 3}
        if not searching:
            here = sorted(here, key=lambda b: (order.get(b.group, 4), b.group.lower()))
        last = None
        for b in here[:400]:
            if not searching and b.group != last:
                h = QLabel(b.group)
                h.setObjectName("h2")
                col.addWidget(h)
                last = b.group
            row = Row(b, T("changed"))
            row.change.connect(self.change)
            row.more.connect(self.more)
            col.addWidget(row)
        if not here:
            col.addWidget(QLabel(T("Nothing found. Try another word.") if searching else T("No keybinds here.")))
        elif not searching:
            h = QLabel(T("In most apps"))
            h.setObjectName("h2")
            col.addWidget(h)
            for name, keys, _w in K.EVERYWHERE:
                r = QHBoxLayout()
                r.setContentsMargins(12, 5, 44, 5)
                r.addWidget(QLabel(T(name)), 1)
                k = QLabel(keys)
                k.setObjectName("subtitle")
                r.addWidget(k)
                col.addLayout(r)
        col.addStretch(1)
        at = self.area.verticalScrollBar().value()
        self.area.setWidget(page)
        if not searching:
            QTimer.singleShot(0, lambda: self.area.verticalScrollBar().setValue(at))

    # ------------------------------------------------------------ changing
    def ask(self, bind):
        """New keys for it, taken away from what had them if you agree."""
        d = Press(self, self.desk, bind.name)
        return d.key if d.exec() and d.key and self.free(d.key, bind) else None

    def free(self, key, bind=None):
        word = shown(key) if isinstance(key, int) else K.xfce_keys(key)
        for other in [b for b in self.binds if b is not bind and key in b.keys]:
            box = QMessageBox(QMessageBox.Icon.Question, T("Those keys are taken"), f"{word} " + T("is now for") + f" “{other.name}”.", parent=self)
            box.setInformativeText(T("Use it here instead?"))
            yes = box.addButton(T("Use it here"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(T("Cancel"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not yes:
                return False
            self.save(other, [k for k in other.keys if k != key])
        return True

    def save(self, bind, keys):
        try:
            self.desk.set(bind, keys)
            word = " or ".join(bind.text())
            self.note.setText(f"{bind.name}: {word}" if word else f"{bind.name}: " + T("no keys"))
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.note.setText(T("That didn't work:") + f" {e}")
        self.show_them()

    def change(self, bind):
        key = self.ask(bind)
        if key:
            self.save(bind, [key] + [k for k in bind.keys[1:] if k != key])

    def more(self, bind, button):
        m = QMenu(self)
        if bind.keys:
            m.addAction(T("Add more keys for it"), lambda: (lambda k: k and self.save(bind, [x for x in bind.keys if x != k] + [k]))(self.ask(bind)))
            mine = isinstance(self.desk, KDE) and bind.ident[0].startswith(OWN)
            m.addAction(T("Delete it") if mine else T("Take its keys away"), lambda: self.drop(bind, mine))
        if bind.usual and sorted(map(str, bind.keys)) != sorted(map(str, bind.usual)):
            m.addAction(T("Back to normal") + f" ({' or '.join(Bind('', '', bind.usual, [], None).text())})", lambda: self.normal(bind))
        if not m.isEmpty():
            m.exec(button.mapToGlobal(button.rect().bottomLeft()))

    def drop(self, bind, mine):
        try:
            self.desk.forget(bind)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.note.setText(T("That didn't work:") + f" {e}")
        if mine:
            self.binds.remove(bind)
        self.show_them()

    def normal(self, bind):
        if all(self.free(k, bind) for k in bind.usual):
            self.save(bind, bind.usual)

    def add(self):
        d = Add(self)
        if not d.exec():
            return
        app, command = d.picked(), d.command.text().strip()
        if command:
            app = None
        name = app[0] if app else command[:60]
        press = Press(self, self.desk, name)
        if not (press.exec() and press.key and self.free(press.key)):
            return
        try:
            self.desk.add(name, press.key, app[1] if app else "", command)
            self.load()
            self.note.setText(f"{name}: {shown(press.key) if isinstance(press.key, int) else K.xfce_keys(press.key)}")
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.note.setText(T("That didn't work:") + f" {e}")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.find.clear() if self.find.text() else self.close()


def first():
    """Give Meta+K and Meta+. to Devium's own windows, unless you use them for something else. KDE's emoji window makes room."""
    desk = desktop()
    if not desk:
        return 0
    kde = isinstance(desk, KDE)
    mods = Qt.KeyboardModifier.MetaModifier
    dot = QKeyCombination(mods, Qt.Key.Key_Period).toCombined()
    for b in desk.load() if kde else []:
        if b.ident[0] == "org.kde.plasma.emojier.desktop" and dot in b.keys:
            desk.set(b, [])
    for app, name, key in (("devium-keys", "Keybinds", Qt.Key.Key_K), ("devium-emoji", "Emoji", Qt.Key.Key_Period)):
        key = QKeyCombination(mods, key).toCombined() if kde else {"devium-keys": "<Super>k", "devium-emoji": "<Super>period"}[app]
        binds = desk.load()
        if any(b.ident[0] == app + ".desktop" or b.ident[-1] == app for b in binds if b.keys):
            continue
        has_it = [b for b in binds if key in b.keys]
        if has_it:
            continue
        if kde:
            desk.launcher(app + ".desktop", name, key, "Devium")
        else:
            desk.set(Bind("Devium", name, [], [], ("commands", app)), [key])
    return 0


def main():
    if sys.argv[1:] == ["--first"]:
        try:
            return first()
        except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as e:
            print(e)
            return 1
    app = QApplication(sys.argv)
    app.setApplicationName("Devium Keybinds")
    app.setDesktopFileName("devium-keys")
    ui.style_app(app)
    w = Keys(desktop())
    if len(sys.argv) > 1:
        w.find.setText(" ".join(sys.argv[1:]))
    w.show()
    w.activateWindow()
    w.find.setFocus()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
