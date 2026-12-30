"""The button that takes every Devium look and feature off the desktop, and the one that brings them back.
Used by Devium Tools > Make it yours and by Devium Configure > Customise."""
import os

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QLabel, QMessageBox, QProgressBar, QVBoxLayout, QWidget

import devium_base as base
from wrap import LongButton

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "devium_base.py")
try:
    from devium_ui import T
except ImportError:
    def T(text):
        return text


class Box(QWidget):
    def __init__(self, parent=None, after=None):
        super().__init__(parent)
        self.after, self.proc = after or (lambda: None), None
        l = QVBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        self.text, self.button, self.bar = QLabel(), LongButton(), QProgressBar()
        self.text.setObjectName("subtitle")
        self.text.setWordWrap(True)
        self.bar.setRange(0, 0)
        self.bar.hide()
        self.button.clicked.connect(self.ask)
        self.button.setMinimumHeight(40)
        for w in (self.text, self.button, self.bar):
            l.addWidget(w)
        self.setVisible(bool(base.NAME))
        self.show_state()

    def show_state(self, note=""):
        on = base.on_base()
        if on and not os.path.isdir(base.KEPT):      # plain KDE from the installer: there is no Devium look to bring back
            self.button.setText(T("Open Devium Configure"))
            self.text.setText(note or T("This is plain {name}. For Devium's dock, colours and icons, pick a Devium theme in Devium Configure.")
                              .replace("{name}", base.NAME))
            return
        self.button.setText(T("Bring all Devium features back") if on else
                            T("Remove all Devium Customise features and have base {name} (you may download these again later)")
                            .replace("{name}", base.NAME))
        self.text.setText(note or (T("This is base {name}. Your Devium desktop is saved, just as it was.") if on else
                                   T("Want plain {name}, the way its makers ship it? Your files and apps stay."))
                          .replace("{name}", base.NAME))

    def ask(self):
        on = base.on_base()
        if on and not os.path.isdir(base.KEPT):
            QProcess.startDetached("devium-setup-wizard", [])
            return
        if on:
            text = T("Your Devium look, dock, widgets and tweaks come back exactly as they were. Changes you made to the base desktop go.")
        else:
            text = T("This takes off: the Devium theme, icons, dock, widgets, tiling, gestures, tweaks, sounds, pointer, ArchPill and the "
                     "small background helpers.\n\nThis stays: your files, apps, passwords and Wi-Fi, and Devium Tools, so you can "
                     "bring it all back with one button.")
            if base.NAME == "Hyprland":
                text += "\n\n" + T("Base Hyprland has no bar and no wallpaper of its own. Super+Q opens the terminal, Super+M logs out, and "
                                   "Super+Shift+D opens this page.")
        box = QMessageBox(QMessageBox.Icon.Question, T("Bring Devium back?") if on else T("Go to base {name}?").replace("{name}", base.NAME),
                          text, QMessageBox.StandardButton.Cancel, self)
        yes = box.addButton(T("Bring it back") if on else T("Remove them"), QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is yes:
            self.go("back" if on else "go")

    def go(self, what):
        self.button.setEnabled(False)
        self.bar.show()
        self.text.setText(T("Working… your screen may flicker for a moment."))
        self.proc = p = QProcess(self)

        def done(code=1, *_a):
            said = bytes(p.readAllStandardOutput() if code == 0 else p.readAllStandardError()).decode(errors="replace").strip()
            self.proc = None
            self.bar.hide()
            self.button.setEnabled(True)
            last = said.splitlines()[-1] if said else ""
            self.show_state(T(last) if last else T("That did not work. Nothing else was changed."))
            self.after()
        p.finished.connect(done)
        p.start("python3", [TOOL, what])
