#!/bin/bash
# The emoji menu on real KDE (KWin on a pretend screen, in a container): does the emoji land in the app you were typing in,
# does your clipboard come back, and is it copied when you weren't typing?
pacman -Syu --noconfirm --needed kwin plasma-workspace plasma-desktop konsole zenity wl-clipboard python-pyqt6 xorg-xwayland noto-fonts-emoji noto-fonts kwindowsystem >/tmp/pac 2>&1 || { tail -5 /tmp/pac; exit 1; }
R=/repo/profile/airootfs/usr
ln -s $R/lib/devium /usr/lib/devium; ln -s $R/share/devium /usr/share/devium
ln -s $R/share/applications/devium-*.desktop /usr/share/applications/; ln -s $R/local/bin/devium-* /usr/local/bin/
useradd -m t
cat > /tmp/app.py <<'P'
# app.py KIND NAME: a small app that writes what is in it to /tmp/got
import sys
from PyQt6.QtCore import QTimer, QStringListModel
from PyQt6.QtWidgets import QApplication, QLineEdit, QListView, QPushButton, QTextEdit
a = QApplication(sys.argv[:1]); a.setDesktopFileName(sys.argv[2])
w = {"line": QLineEdit, "text": QTextEdit, "button": QPushButton, "list": QListView}[sys.argv[1]]()
if sys.argv[1] == "list": w.m = QStringListModel(["a", "b"]); w.setModel(w.m)
w.resize(400, 200); w.show(); w.activateWindow(); w.setFocus()
get = {"line": lambda: w.text(), "text": lambda: w.toPlainText()}.get(sys.argv[1], lambda: "-")
t = QTimer(); t.timeout.connect(lambda: open("/tmp/got", "w").write(get())); t.start(100); a.exec()
P
cat > /tmp/keys.py <<'P'
# keys.py WORD: types a word and Enter, like a keyboard
import os, sys, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
from PyQt6.QtGui import QGuiApplication
a = QGuiApplication([]); import type_into as t
e = t.Eis(); print("keyboard", e.wait(2), "text", bool(e.texter))
L = dict(zip("qwertyuiop", range(16, 26))) | dict(zip("asdfghjkl", range(30, 39))) | dict(zip("zxcvbnm", range(44, 51)))
for c in sys.argv[1]: e.press(28 if c == "!" else L[c]); time.sleep(.03)
time.sleep(.2)
P
cat > /tmp/go.sh <<'T'
export HOME=/home/t XDG_RUNTIME_DIR=/tmp/rt LANG=C.UTF-8 QT_LOGGING_RULES="*.debug=false" XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 KDE_FULL_SESSION=true; mkdir -m700 -p $XDG_RUNTIME_DIR; bad=0; cd
kwin_wayland --virtual --width 1200 --height 800 --no-lockscreen --xwayland >/tmp/kwin.log 2>&1 & for i in $(seq 40); do [[ -S $XDG_RUNTIME_DIR/wayland-0 ]] && break; sleep .3; done; sleep 2
export WAYLAND_DISPLAY=wayland-0 QT_QPA_PLATFORM=wayland DISPLAY=:0
dbus-update-activation-environment WAYLAND_DISPLAY QT_QPA_PLATFORM DISPLAY XDG_CURRENT_DESKTOP XDG_RUNTIME_DIR LANG
plasmashell >/tmp/plasma.log 2>&1 & for i in $(seq 40); do busctl --user status org.kde.klipper >/dev/null 2>&1 && break; sleep .4; done; sleep 3
[[ ${1:-} == alone ]] && { kill %2; sleep 2; }      # without Klipper
busctl --user call org.kde.klipper /klipper org.kde.klipper.klipper setClipboardContents s hello; busctl --user call org.kde.klipper /klipper org.kde.klipper.klipper getClipboardHistoryMenu; true
check() { if [[ $1 == 0 ]]; then echo "$(date +%T) OK    $2"; else echo "$(date +%T) WRONG $2"; bad=$((bad+1)); fi; }
# try WHAT WANT(typed|copied) COMMAND...
try() { local what=$1 want=$2; shift 2; rm -f /tmp/got; timeout 5 wl-copy "my old text"; sleep .5; "$@" >/tmp/app.log 2>&1 & local p=$!; sleep ${wait:-2}
    timeout 20 python3 /usr/lib/devium/emoji_menu.py >/tmp/menu.log 2>&1 & local m=$!; sleep 1.6; timeout 10 python3 /tmp/keys.py 'party!' >/tmp/keys.log 2>&1; wait $m; local how=$?; sleep 1.8
    [[ $what == *enter* ]] && { timeout 10 python3 /tmp/keys.py '!' >/dev/null 2>&1; sleep .5; }
    local clip; clip=$(timeout 3 wl-paste -n 2>&1); echo "   exit $how, in the app: $(cat /tmp/got 2>/dev/null), clipboard: $clip   $(head -1 /tmp/keys.log)"; tail -6 /tmp/menu.log
    if [[ $want == typed ]]; then [[ $how == 0 && $(cat /tmp/got) == *🎉* ]]; check $? "$what: typed"; [[ $clip == "my old text" ]]; check $? "   the old clipboard is back"
    elif [[ $want == both ]]; then [[ $(cat /tmp/got) == *🎉* && $clip == 🎉 ]]; check $? "$what: typed and copied"
    else [[ $how == 3 && $clip == 🎉 ]]; check $? "$what: copied"; fi
    kill $p 2>/dev/null; pkill -x zenity; sleep .4; }
python3 /repo/.github/try.py; exit; #TRY
python3 /repo/tools/test/keybinds_kde.py 2>&1 | grep -v "^qt\|^kf"; check ${PIPESTATUS[0]} "keybinds on real KDE"
A="python3 /tmp/app.py"
try "a text field" typed $A line test.app
try "a big text field" typed $A text test.app
try "a button, no text" copied $A button test.app
try "an older (X11) app" typed env QT_QPA_PLATFORM=xcb $A line test.app
try "a GTK app (enter)" typed sh -c 'zenity --entry > /tmp/got'
wait=4 try "a terminal (enter)" typed konsole -e sh -c 'read x; echo "$x" > /tmp/got; sleep 9'
try "a name in the file manager" both $A line org.kde.dolphin
try "files in the file manager" copied $A list org.kde.dolphin
try "nothing open" copied true
tail -3 /tmp/kwin.log; [[ $bad == 0 ]] && echo "ALL GOOD" || echo "$bad WRONG"; kill %1 %2 2>/dev/null; exit $bad
T
chmod 755 /tmp/go.sh /tmp/*.py; chmod 1777 /tmp; timeout -k 3 240 su t -c "dbus-run-session bash /tmp/go.sh $1" >/tmp/out 2>&1; c=$?; grep -vE "dbus-daemon|xdg-desktop-portal|SpiReg|^$" /tmp/out; exit $c
