#!/usr/bin/env python3
"""devium-emoji: the emoji menu (Meta+.). Click one, or search and press Enter: it goes straight into the text you were typing.
If you weren't typing anywhere, it's copied instead. Press Meta+. again or Esc to close it."""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PyQt6.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer, pyqtClassInfo, pyqtSlot      # noqa: E402
from PyQt6.QtDBus import QDBusConnection, QDBusInterface      # noqa: E402
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QPainter, QStandardItem, QStandardItemModel      # noqa: E402
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout, QLabel, QLineEdit, QListView, QMenu, QStyle,      # noqa: E402
                             QStyledItemDelegate, QToolButton, QVBoxLayout, QWidget)

import devium_ui as ui      # noqa: E402
import type_into      # noqa: E402

try:
    from devium_i18n import T
except ImportError:
    def T(s):
        return s

DATA = "/usr/share/devium/emoji.json"
STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "devium", "emoji.json")
TABS = ["🕘", "😀", "👋", "🐻", "🍔", "🚗", "⚽", "💡", "❤️", "🏁"]
TONES = ["✋", "✋🏻", "✋🏼", "✋🏽", "✋🏾", "✋🏿"]
CELL = 46
NAME = Qt.ItemDataRole.UserRole + 1


def load():
    with open(DATA, encoding="utf-8") as f:
        d = json.load(f)
    return d["groups"], d["emoji"]


def remembered():
    try:
        with open(STATE, encoding="utf-8") as f:
            d = json.load(f)
        return {"recent": [str(x) for x in d.get("recent", [])][:36], "tone": int(d.get("tone", 0)) % 6}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"recent": [], "tone": 0}


def remember(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + ".new", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(STATE + ".new", STATE)


def toned(e, tone):
    return e[4][tone - 1] if tone and len(e) > 4 else e[0]


def search(emoji, text):
    """Best first: the name itself, names with every word, then words people use for it."""
    words = re.findall(r"\w+", text.lower())
    if not words:
        return []
    out = []
    for n, e in enumerate(emoji):
        name = re.findall(r"\w+", e[1].lower())
        more = e[2].lower().split()
        score = 0
        for w in words:
            p = 6 if w in name else 4 if w in more else 3 if any(x.startswith(w) for x in name) else 2 if any(x.startswith(w) for x in more) else 0
            if not p:
                break
            score += p
        else:
            out.append((-score - (4 if name == words else 0), n, e))
    return [e for _s, _n, e in sorted(out, key=lambda x: x[:2])]


class Cell(QStyledItemDelegate):
    def sizeHint(self, _o, _i):
        return QSize(CELL, CELL)

    def paint(self, p, option, index):
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if option.state & (QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_MouseOver):
            c = QColor(ui.ACCENT_LINE)
            c.setAlpha(120 if option.state & QStyle.StateFlag.State_Selected else 60)
            p.setBrush(c)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(option.rect.adjusted(2, 2, -2, -2), 10, 10)
        f = QFont(option.font)
        f.setPixelSize(27)
        p.setFont(f)
        p.setPen(option.palette.text().color())
        p.drawText(QRect(option.rect), Qt.AlignmentFlag.AlignCenter, index.data())
        p.restore()


@pyqtClassInfo("D-Bus Interface", "org.devium.Emoji")
class Again(QObject):
    """Pressing the keys a second time closes the menu."""

    def __init__(self, window):
        super().__init__(window)
        self.window_ = window

    @pyqtSlot()
    def again(self):
        QTimer.singleShot(0, self.window_.leave)


class Menu(QWidget):
    def __init__(self, typist):
        super().__init__()
        self.typist, self.state, self.busy = typist, remembered(), False
        self.groups, self.emoji = load()
        self.by_char = {c: e for e in self.emoji for c in [e[0], *(e[4] if len(e) > 4 else [])]}
        self.setWindowTitle(T("Emoji"))
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        box = QWidget()
        box.setObjectName("box")
        box.setStyleSheet(f"""
            QWidget#box {{ background: palette(window); border: 1px solid {ui.ACCENT_LINE}; border-radius: 18px; }}
            QListView {{ border: none; background: transparent; }}
            QToolButton {{ border: none; border-radius: 9px; padding: 3px; font-size: 15pt; }}
            QToolButton:hover {{ background: palette(mid); }}
            QToolButton:checked {{ border-bottom: 3px solid {ui.ACCENT_LINE}; border-radius: 4px; }}
            QToolButton::menu-indicator {{ image: none; }}""")
        outer.addWidget(box)
        col = QVBoxLayout(box)
        col.setContentsMargins(14, 14, 14, 10)
        self.find = QLineEdit()
        self.find.setPlaceholderText(T("Search emoji"))
        self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(self.show_them)
        self.find.returnPressed.connect(self.pick)
        self.find.installEventFilter(self)
        self.tone = QToolButton()
        self.tone.setToolTip(T("Skin colour"))
        self.tone.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        m = QMenu(self)
        for n, t in enumerate(TONES):
            m.addAction(t, lambda n=n: self.use_tone(n))
        self.tone.setMenu(m)
        self.tone.setText(TONES[self.state["tone"]])
        top = QHBoxLayout()
        top.addWidget(self.find, 1)
        top.addWidget(self.tone)
        col.addLayout(top)
        self.tabs, bar = QButtonGroup(self), QHBoxLayout()
        bar.setSpacing(2)
        for n, t in enumerate(TABS):
            b = QToolButton()
            b.setText(t)
            b.setCheckable(True)
            b.setToolTip(T("Used lately") if n == 0 else T(self.groups[n - 1]))
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setFixedSize(43, 38)
            self.tabs.addButton(b, n)
            bar.addWidget(b)
        self.tabs.idClicked.connect(lambda _n: (self.find.clear(), self.show_them(), self.find.setFocus()))
        col.addLayout(bar)
        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setUniformItemSizes(True)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMouseTracking(True)
        self.view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.view.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setItemDelegate(Cell(self.view))
        self.model = QStandardItemModel(self)
        self.view.setModel(self.model)
        self.view.setFixedSize(CELL * 9 + 18, CELL * 7)
        self.view.clicked.connect(self.pick)
        self.view.selectionModel().currentChanged.connect(lambda i, _o: self.name.setText(i.data(NAME) or ""))
        self.view.entered.connect(lambda i: self.name.setText(i.data(NAME) or ""))
        col.addWidget(self.view)
        self.name = QLabel()
        self.name.setObjectName("subtitle")
        self.name.setMinimumHeight(22)
        col.addWidget(self.name)
        self.tabs.button(0 if self.state["recent"] else 1).setChecked(True)
        self.show_them()

    def use_tone(self, n):
        self.state["tone"] = n
        self.tone.setText(TONES[n])
        remember(self.state)
        self.show_them()

    def show_them(self, _t=""):
        text, tab = self.find.text().strip(), self.tabs.checkedId()
        if text:
            rows = [(toned(e, self.state["tone"]), e[1]) for e in search(self.emoji, text)[:150]]
        elif tab == 0:
            rows = [(c, self.by_char[c][1]) for c in self.state["recent"] if c in self.by_char]
        else:
            rows = [(toned(e, self.state["tone"]), e[1]) for e in self.emoji if e[3] == tab - 1]
        self.model.clear()
        for c, name in rows:
            it = QStandardItem(c)
            it.setEditable(False)
            it.setData(name[:1].upper() + name[1:], NAME)
            self.model.appendRow(it)
        self.view.scrollToTop()
        if rows:
            self.view.setCurrentIndex(self.model.index(0, 0))
        else:
            self.name.setText(T("No emoji found. Try another word.") if text else T("The ones you use show up here."))

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Type.KeyPress:
            key, row = e.key(), self.view.currentIndex().row()
            step = {Qt.Key.Key_Down: 9, Qt.Key.Key_Up: -9, Qt.Key.Key_PageDown: 63, Qt.Key.Key_PageUp: -63}.get(key, 0)
            if key in (Qt.Key.Key_Left, Qt.Key.Key_Right) and not e.modifiers():
                step = 1 if key == Qt.Key.Key_Right else -1
            if step:
                if self.model.rowCount():
                    self.view.setCurrentIndex(self.model.index(max(0, min(self.model.rowCount() - 1, row + step)), 0))
                return True
            if key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                self.tabs.button((self.tabs.checkedId() + (1 if key == Qt.Key.Key_Tab else -1)) % len(TABS)).click()
                return True
            if key == Qt.Key.Key_Escape:
                self.leave()
                return True
        return super().eventFilter(obj, e)

    def pick(self, index=None):
        index = index if hasattr(index, "data") else self.view.currentIndex()
        c = index.data() if index and index.isValid() else ""
        if not c or self.busy:
            return
        self.busy = True
        self.state["recent"] = [c] + [x for x in self.state["recent"] if x != c][:35]
        remember(self.state)
        self.typist.put(c, self, lambda how: self.over(c, how))

    def over(self, c, how):
        if how != "typed":
            try:
                subprocess.Popen(["notify-send", "-a", "Devium", "-t", "2500", "-i", "face-smile", f"{c}  " + T("Copied"), T("Paste it with Ctrl+V.")])
            except OSError:
                pass
        QApplication.exit(0 if how == "typed" else 3)

    def leave(self):
        if not self.busy:
            QApplication.exit(1)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Devium Emoji")
    app.setDesktopFileName("devium-emoji")
    app.setQuitOnLastWindowClosed(False)
    ui.style_app(app)
    bus = QDBusConnection.sessionBus()
    if not bus.registerService("org.devium.Emoji"):
        QDBusInterface("org.devium.Emoji", "/menu", "org.devium.Emoji").call("again")
        return 0
    w = Menu(type_into.Typist())
    bus.registerObject("/menu", Again(w), QDBusConnection.RegisterOption.ExportAllSlots)
    w.adjustSize()
    if not type_into.on_wayland():
        r = QGuiApplication.primaryScreen().availableGeometry()
        w.move(r.center() - w.rect().center())
    w.show()
    w.activateWindow()
    w.find.setFocus()
    seen = []

    def state(s):      # a click somewhere else closes it
        if s == Qt.ApplicationState.ApplicationActive:
            seen.append(1)
        elif seen and s == Qt.ApplicationState.ApplicationInactive:
            w.leave()
    app.applicationStateChanged.connect(state)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
