#!/usr/bin/env python3
"""Devium Nurse as a window: how the computer is doing, and which app uses what. The numbers come from the nurse command."""
import glob
import importlib.machinery
import importlib.util
import os
import re
import signal
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

from PyQt6.QtCore import QEvent, Qt, QTimer                                   # noqa: E402
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut                         # noqa: E402
from PyQt6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,      # noqa: E402
                             QMessageBox, QProgressBar, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import devium_ui as ui                                                         # noqa: E402
from devium_i18n import T                                                      # noqa: E402

_loader = importlib.machinery.SourceFileLoader("nurse", os.path.join(HERE, "..", "..", "local", "bin", "nurse"))
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("nurse", _loader))
_loader.exec_module(N)

LEVEL = ("", "#e0a03c", "#e0626f")
ROLE = Qt.ItemDataRole.UserRole


def icon_names():
    """{app name: icon} from the app menu."""
    out = {}
    dirs = [os.path.expanduser("~/.local/share")] + os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":") + \
        ["/var/lib/flatpak/exports/share"]
    for d in dict.fromkeys(dirs):
        for f in glob.glob(os.path.join(d, "applications", "*.desktop")):
            entry = N.read(f).split("\n[", 1)[0]
            name, icon = re.search(r"^Name=(.+)", entry, re.M), re.search(r"^Icon=(.+)", entry, re.M)
            if name and icon:
                out.setdefault(name[1].strip(), icon[1].strip())
    return out


class Row(QTreeWidgetItem):
    def __lt__(self, other):
        c = self.treeWidget().sortColumn()
        if c in (1, 2):
            return self.data(c, ROLE) < other.data(c, ROLE)
        return self.text(c).lower() < other.text(c).lower()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Devium Nurse")
        self.setWindowIcon(QIcon.fromTheme("devium", ui.app_icon()))
        self.resize(760, 640)
        N.NAMES.update(N.desktop_names())
        self.pictures, self.icons = icon_names(), {}
        self.nurse, self.apps, self.closing, self.hold = N.Nurse(), [], None, 0
        col = QVBoxLayout(self)
        col.setContentsMargins(20, 16, 20, 16)
        col.setSpacing(10)
        self.says, self.up = QLabel(), QLabel()
        self.says.setObjectName("h2")
        self.says.setWordWrap(True)
        self.up.setObjectName("subtitle")
        col.addWidget(self.says)
        col.addWidget(self.up)
        self.grid = QGridLayout()
        self.grid.setColumnStretch(1, 1)
        self.grid.setHorizontalSpacing(12)
        col.addLayout(self.grid)
        self.bars = {}
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(T("Search"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.fill)
        self.show_what = QComboBox()
        for key, name in (("all", T("Everything")), ("apps", T("Your apps")), ("background", T("In the background"))):
            self.show_what.addItem(name, key)
        self.show_what.currentIndexChanged.connect(self.fill)
        top.addWidget(self.search, 1)
        top.addWidget(self.show_what)
        col.addLayout(top)
        self.list = QTreeWidget()
        self.list.setHeaderLabels([T("Name"), "RAM", "CPU", T("Kind")])
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.setAlternatingRowColors(True)
        self.list.setSortingEnabled(True)
        self.list.sortByColumn(1, Qt.SortOrder.DescendingOrder)
        head = self.list.header()
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c, w in ((1, 100), (2, 80), (3, 120)):
            head.resizeSection(c, w)
        self.list.itemSelectionChanged.connect(self.chosen)
        col.addWidget(self.list, 1)
        low = QHBoxLayout()
        self.note = QLabel()
        self.note.setObjectName("subtitle")
        self.note.setWordWrap(True)
        self.stop = QPushButton(T("Close this app"))
        self.stop.setIcon(QIcon.fromTheme("window-close"))
        self.stop.clicked.connect(self.close_app)
        low.addWidget(self.note, 1)
        low.addWidget(self.stop)
        col.addLayout(low)
        QShortcut(QKeySequence(Qt.Key.Key_Delete), self.list, self.close_app)
        QShortcut(QKeySequence.StandardKey.Find, self, self.search.setFocus)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.look)
        self.nurse.apps()      # the first look only starts the CPU count
        QTimer.singleShot(250, self.look)
        self.timer.start(2000)
        self.chosen()

    def changeEvent(self, e):
        if e.type() == QEvent.Type.WindowStateChange:      # no work while nobody can see it
            self.timer.stop() if self.isMinimized() else self.timer.start(2000)
        super().changeEvent(e)

    def look(self):
        self.apps, v = self.nurse.apps(), self.nurse.vitals()
        level, text = N.verdict(v, self.apps)
        self.says.setText(text)
        self.says.setStyleSheet(f"color: {LEVEL[level]};" if level else "")
        self.up.setText(N.footer(v).replace("   ", "  ·  "))
        for label, share, text in N.gauges(v):
            if label not in self.bars:
                name, bar, words = QLabel(label), QProgressBar(), QLabel()
                bar.setRange(0, 1000)
                bar.setTextVisible(False)
                bar.setFixedHeight(10)
                for c, w in enumerate((name, bar, words)):
                    self.grid.addWidget(w, len(self.bars), c)
                self.bars[label] = (bar, words)
            bar, words = self.bars[label]
            bar.setValue(round(min(max(share, 0), 1) * 1000))
            bar.setStyleSheet(f"QProgressBar::chunk {{ background: {LEVEL[2 if share > .9 else 1]}; }}" if share > .75 else "")
            words.setText(text)
        self.fill()
        self.still_there()

    def icon(self, name):
        if name not in self.icons:
            i = self.pictures.get(name, "")
            self.icons[name] = QIcon(i) if i.startswith("/") else QIcon.fromTheme(i or "application-x-executable")
        return self.icons[name]

    def fill(self, *_a):
        """The list, changed in place: what you chose and where you scrolled stay."""
        word = self.search.text().strip().lower()
        rows = {(a["name"], a["uid"]): a for a in N.ordered(self.apps, "ram", self.show_what.currentData())
                if word in a["name"].lower() or word in a["prog"].lower()}
        self.list.setUpdatesEnabled(False)
        self.list.setSortingEnabled(False)
        have = {}
        for i in reversed(range(self.list.topLevelItemCount())):
            it = self.list.topLevelItem(i)
            key = it.data(0, ROLE)
            if key in rows:
                have[key] = it
            else:
                self.list.takeTopLevelItem(i)
        for key, a in rows.items():
            it = have.get(key)
            if it is None:
                it = Row()
                it.setData(0, ROLE, key)
                it.setIcon(0, self.icon(a["name"]))
                it.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                it.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.list.addTopLevelItem(it)
            n = len(a["pids"])
            for c, text in enumerate((a["name"] + (f"  ({n})" if n > 1 else ""), N.human(a["ram"]), f"{a['cpu']:.1f}%",
                                      T("App") if a["app"] else T("Background") if a["uid"] == N.ME else T("System"))):
                it.setText(c, text)
            it.setData(1, ROLE, a["ram"])
            it.setData(2, ROLE, a["cpu"])
        self.list.setSortingEnabled(True)
        self.list.setUpdatesEnabled(True)
        self.chosen()

    def app(self):
        it = self.list.selectedItems()
        key = it[0].data(0, ROLE) if it else None
        return next((a for a in self.apps if (a["name"], a["uid"]) == key), None)

    def chosen(self):
        a = self.app()
        self.stop.setEnabled(bool(a) and a["uid"] == N.ME and a["prog"] not in N.KEEP and str(os.getpid()) not in [p for p, _s in a["pids"]])
        if a and not self.stop.isEnabled():
            self.note.setText(T("{app} belongs to the system or your desktop, so it stays open.").replace("{app}", a["name"]))
        elif not self.closing and time.monotonic() > self.hold:
            self.note.setText("" if a else T("Choose an app to close it."))

    def ask(self, title, text):
        return QMessageBox.question(self, title, text) == QMessageBox.StandardButton.Yes

    def close_app(self):
        a = self.app()
        if a and self.stop.isEnabled() and self.ask(T("Close this app"), T("Close {app}? Unsaved work in it can be lost.").replace("{app}", a["name"])):
            self.closing = (a, time.monotonic())
            self.note.setText(N.close(a))
            QTimer.singleShot(700, self.look)

    def still_there(self):
        """An app that hasn't closed after a few seconds: offer to force it."""
        if not self.closing:
            return
        a, when = self.closing
        now = next((b for b in self.apps if (b["name"], b["uid"]) == (a["name"], a["uid"])), None)
        left = [p for p in a["pids"] if now and p in now["pids"]]
        if not left:
            self.closing, self.hold = None, time.monotonic() + 5
            self.note.setText(T("{app} is closed.").replace("{app}", a["name"]))
        elif time.monotonic() - when > 5:
            self.closing = None
            if self.ask(T("Close this app"), T("{app} doesn't react. Force it to close? Unsaved work in it is lost.").replace("{app}", a["name"])):
                self.note.setText(N.close({**a, "pids": left}, signal.SIGKILL))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Devium Nurse")
    app.setDesktopFileName("devium-nurse")
    ui.style_app(app)
    w = Window()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
