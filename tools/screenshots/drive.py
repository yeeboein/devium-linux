#!/usr/bin/env python3
"""Open a Devium app and press its buttons, for screenshots:  drive.py SCRIPT [ARG...] -- ACTION...

  click:TEXT   press the button that starts with TEXT        row:TEXT    pick TEXT in a list
  type:TEXT    write TEXT in the search box                  go:PAGE     Devium Configure: open a page
  size:WxH     make the window this big                      end         scroll to the end        wait:N  seconds
"""
import runpy
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QAbstractButton, QApplication, QLabel, QLineEdit, QListWidget, QScrollArea

i = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
args, actions = sys.argv[1:i], sys.argv[i + 1:]


def tops():
    w = [w for w in QApplication.topLevelWidgets() if w.isVisible()]
    modal = QApplication.activeModalWidget()
    return [modal] if modal else w


def find(kind, ok=lambda w: True):
    return next((c for t in tops() for c in ([t] if isinstance(t, kind) else []) + t.findChildren(kind) if c.isVisible() and ok(c)), None)


def says(w, text):
    words = [w.text()] if hasattr(w, "text") else []
    words += [x.text() for x in w.findChildren(QLabel)]
    return any(x.replace("&", "").startswith(text) for x in words)


def do(action):
    what, _s, text = action.partition(":")
    print("do", action, flush=True)
    if what == "click":
        b = find(QAbstractButton, lambda w: says(w, text))
        b.click() if b else print("NO BUTTON", text, flush=True)
    elif what == "row":
        for box in [c for t in tops() for c in t.findChildren(QListWidget)]:
            for n in range(box.count()):
                if box.item(n).text().startswith(text):
                    return box.setCurrentRow(n)
        print("NO ROW", text, flush=True)
    elif what == "type":
        e = find(QLineEdit)
        e.setText(text) if e else print("NO BOX", flush=True)
    elif what == "size":
        tops()[0].resize(*map(int, text.split("x")))
    elif what == "go":
        w = next(t for t in tops() if hasattr(t, "steps"))
        w.go(next(n for n in range(w.steps.count()) if w.steps.item(n).text().startswith(text)))
    elif what == "end":
        for s in [c for t in tops() for c in t.findChildren(QScrollArea) if c.isVisible()]:
            s.verticalScrollBar().setValue(s.verticalScrollBar().maximum())


def start(old):
    def run(*_a):
        at = 1200
        for a in actions:
            if a.startswith("wait:"):
                at += int(float(a[5:]) * 1000)
            else:
                QTimer.singleShot(at, lambda a=a: do(a))      # by the clock: a window that opens doesn't hold up the next one
                at += 700
        return old()
    return run


for kind in (QApplication, QGuiApplication):
    kind.exec = start(kind.exec)
sys.argv = args
sys.path.insert(0, "/usr/lib/devium")
runpy.run_path(args[0], run_name="__main__")
