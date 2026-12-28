"""The Meta+K window on real KDE: reads, changes, adds and removes keybinds, and presses them (run by typing.sh)."""
import os
import subprocess
import sys
import time

sys.path.insert(0, "/usr/lib/devium")
sys.dont_write_bytecode = True
from PyQt6.QtCore import Qt, QKeyCombination, QTimer      # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox      # noqa: E402

import keybinds as B      # noqa: E402
import type_into      # noqa: E402

app, bad = QApplication([]), []
eis = type_into.Eis()
eis.wait(2)
META = Qt.KeyboardModifier.MetaModifier
num = lambda key, mods=META: QKeyCombination(mods, key).toCombined()


def spin(s):
    end = time.time() + s
    while time.time() < end:
        app.processEvents()
        time.sleep(.01)


def check(ok, what):
    print(("OK    " if ok else "WRONG "), what, flush=True)
    bad.append(what) if not ok else None


def find(ident, action="_launch"):
    return next((b for b in desk.load() if b.ident[:2] == (ident, action)), None)


desk = B.desktop()
check(isinstance(desk, B.KDE), "it is KDE")
r = subprocess.run([sys.executable, "/usr/lib/devium/keybinds.py", "--first"], capture_output=True, text=True)
print(r.stdout + r.stderr)
check(getattr(find("devium-keys.desktop"), "keys", 0) == [num(Qt.Key.Key_K)], "Meta+K is Keybinds")
check(getattr(find("devium-emoji.desktop"), "keys", 0) == [num(Qt.Key.Key_Period)], "Meta+. is Emoji")
old = find("org.kde.plasma.emojier.desktop")
check(not old or not old.keys, "KDE's own emoji window makes room")
w = B.Keys(desk)
w.show()
w.activateWindow()
spin(.8)
print("   keybinds:", len(w.binds), "with keys:", len([b for b in w.binds if b.keys]), "groups:", sorted({b.group for b in w.binds if b.keys}))
w.grab().save("/out/keys.png") if os.path.isdir("/out") else None

b = desk.add("Write a file", num(Qt.Key.Key_J), command='echo "it works 100%" > /tmp/pressed')
spin(1)
eis.press(125, 36)
spin(1.5)
if not os.path.exists("/tmp/pressed"):
    f = os.path.join(B.APPS, b.ident[0])
    print(open(f).read())
    subprocess.run(["sh", "-c", f"tail -5 /tmp/kwin.log; kioclient exec {f}; sleep 1; cat /tmp/pressed; rm -f /tmp/pressed; which systemd-run gio; ps aux | grep -c dbus; busctl --user list | grep -i systemd"])
    eis.press(125, 37)
    spin(2.5)
    subprocess.run(["sh", "-c", "pgrep -af 'keybinds.py|devium-keys'; pkill -f lib/devium/keybinds.py; tail -5 /tmp/kwin.log"])
check(os.path.exists("/tmp/pressed") and open("/tmp/pressed").read().strip() == "it works 100%", "a command of your own runs")
w.load()
mine = next(x for x in w.binds if x.ident[0] == b.ident[0])
check(mine.group == "Yours" and mine.text() == ["Meta+J"], "it is in the list")

# change it in the window: click, press Meta+J itself first (must not run), here to something new: Meta+H
os.path.exists("/tmp/pressed") and os.unlink("/tmp/pressed")
QTimer.singleShot(900, lambda: eis.press(125, 35))
w.change(mine)
check(mine.text() == ["Meta+H"], f"changed by pressing keys: {mine.text()}")
QTimer.singleShot(900, lambda: eis.press(125, 35))
w.change(mine)
spin(.8)
check(not os.path.exists("/tmp/pressed"), "while you press new keys, the old ones do nothing")
eis.press(125, 35)
spin(1.2)
check(os.path.exists("/tmp/pressed"), "the new keys work")

# taken keys: say yes to the question
keys = next(x for x in w.binds if x.ident[0] == "devium-keys.desktop")
QTimer.singleShot(900, lambda: eis.press(125, 37))


def yes():
    for box in app.topLevelWidgets():
        if isinstance(box, QMessageBox) and box.isVisible():
            print("   it asks:", box.text())
            box.buttons()[0].click() if box.buttons()[0].text() == "Use it here" else box.buttons()[1].click()


QTimer.singleShot(1800, yes)
w.change(mine)
spin(.5)
check(mine.text() == ["Meta+K"] and find("devium-keys.desktop").keys == [], "taken keys move after asking")
w.save(mine, [])
w.save(keys, [num(Qt.Key.Key_K)])
desk.forget(mine)
spin(.5)
check(not find(b.ident[0]) and not os.path.exists(os.path.join(B.APPS, b.ident[0])), "deleting it leaves nothing behind")
lock = next((x for x in desk.load() if x.ident[1] == "Window Close"), None)
desk.set(lock, [num(Qt.Key.Key_Q)])
check(find("kwin", "Window Close").text() == ["Meta+Q"], "a KWin keybind changes")
desk.set(lock, lock.usual)
check(find("kwin", "Window Close").keys == lock.usual, "and goes back to normal")
sys.exit(1 if bad else 0)
