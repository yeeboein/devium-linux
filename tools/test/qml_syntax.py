#!/usr/bin/env python3
"""Every QML file in the project: is it written right? Only the grammar, because KDE's own parts aren't here."""
import glob
import os
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QUrl  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402
from PyQt6.QtQml import QQmlComponent, QQmlEngine  # noqa: E402

app, bad, files = QGuiApplication(sys.argv[:1]), 0, 0
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../profile/airootfs")
for f in sorted(glob.glob(root + "/usr/**/*.qml", recursive=True)):
    files += 1
    engine = QQmlEngine()
    c = QQmlComponent(engine)
    c.setData(open(f, "rb").read(), QUrl("file:///nowhere/x.qml"))
    for e in c.errors():
        if re.search(r"Unexpected token|Expected token|Syntax error|Duplicate|Unterminated|Invalid (?!import)|Illegal|not unique|value set multiple", e.description()):
            bad += 1
            print(f"{os.path.relpath(f, root)}:{e.line()}: {e.description()}")
print(f"   {files} QML files" if not bad else "")
sys.stdout.flush()
os._exit(1 if bad else 0)
