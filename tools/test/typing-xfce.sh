#!/bin/bash
# The emoji menu and the keybinds window on Xfce (real xfwm4 and xfsettingsd on a pretend screen, in a container)
pacman -Syu --noconfirm --needed xorg-server-xvfb xfwm4 xfce4-settings xfconf xfce4-session python-pyqt6 xorg-xprop xclip libxtst noto-fonts-emoji noto-fonts xfce4-terminal >/tmp/pac 2>&1 || { tail -5 /tmp/pac; exit 1; }
R=/repo/profile/airootfs/usr
ln -s $R/lib/devium /usr/lib/devium; ln -s $R/share/devium /usr/share/devium; ln -s $R/local/bin/devium-* /usr/local/bin/; useradd -m t
sed -n "/^cat > \/tmp\/app.py/,/^P$/p" /repo/tools/test/typing.sh > /tmp/mk; bash /tmp/mk
cat > /tmp/keys.py <<'P'
import sys, time
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
import type_into as t
e = t.XTest(); L = dict(zip("qwertyuiop", range(16, 26))) | dict(zip("asdfghjkl", range(30, 39))) | dict(zip("zxcvbnm", range(44, 51)))
if sys.argv[1] == "+": e.press(*[int(x) for x in sys.argv[2:]])
else:
    for c in sys.argv[1]: e.press(28 if c == "!" else L[c]); time.sleep(.03)
time.sleep(.2)
P
cat > /tmp/go.sh <<'T'
export HOME=/home/t XDG_RUNTIME_DIR=/tmp/rt LANG=C.UTF-8 XDG_CURRENT_DESKTOP=XFCE DISPLAY=:9 QT_QPA_PLATFORM=xcb; mkdir -m700 -p $XDG_RUNTIME_DIR; bad=0; cd
Xvfb :9 -screen 0 1200x800x24 >/dev/null 2>&1 & sleep 1; xfsettingsd >/dev/null 2>&1 & xfwm4 >/dev/null 2>&1 & sleep 3
check() { if [[ $1 == 0 ]]; then echo "OK    $2"; else echo "WRONG $2"; bad=$((bad+1)); fi; }
try() { local what=$1 want=$2; shift 2; rm -f /tmp/got; printf "my old text" | xclip -selection clipboard; "$@" >/dev/null 2>&1 & local p=$!; sleep 2
    timeout 20 python3 /usr/lib/devium/emoji_menu.py >/tmp/menu.log 2>&1 & local m=$!; sleep 1.6; python3 /tmp/keys.py 'party!'; sleep .3; wait $m; local how=$?; sleep .5
    [[ $what == *enter* ]] && { python3 /tmp/keys.py '!'; sleep .5; }
    local clip; clip=$(timeout 2 xclip -selection clipboard -o 2>&1); echo "   exit $how, in the app: $(cat /tmp/got 2>/dev/null), clipboard: $clip"; tail -4 /tmp/menu.log
    if [[ $want == typed ]]; then [[ $how == 0 && $(cat /tmp/got) == *🎉* ]]; check $? "$what: typed"; [[ $clip == "my old text" ]]; check $? "   the old clipboard is back"; else [[ $how == 3 && $clip == 🎉 ]]; check $? "$what: copied"; fi
    kill $p 2>/dev/null; sleep .4; }
A="python3 /tmp/app.py"
try "a text field" typed $A line test.app
try "a button, no text" copied $A button test.app
try "a terminal (enter)" typed xfce4-terminal --disable-server -x sh -c 'read x; echo "$x" > /tmp/got; sleep 5'
python3 /usr/lib/devium/keybinds.py --first; xfconf-query -c xfce4-keyboard-shortcuts -l -v | grep -E "devium|override"
xfconf-query -c xfce4-keyboard-shortcuts -p "/commands/custom/<Super>k" | grep -qx devium-keys; check $? "Super+K is Keybinds"
python3 - <<'P'; check $? "keybinds can be added, changed and removed"
import sys, os, time, subprocess
sys.path.insert(0, "/usr/lib/devium"); sys.dont_write_bytecode = True
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
import keybinds as B, type_into
a, x, bad = QApplication([]), type_into.XTest(), []
def spin(s):
    end = time.time() + s
    while time.time() < end: a.processEvents(); time.sleep(.01)
def check(ok, what): print("OK   " if ok else "WRONG", what, flush=True); ok or bad.append(what)
d = B.desktop(); before = len([b for b in d.load() if b.keys])
b = d.add("t", "<Super>j", command="touch /tmp/pressed"); spin(1); x.press(125, 36); spin(1)
check(os.path.exists("/tmp/pressed"), "a command of your own runs")
w = B.Keys(d); w.show(); w.activateWindow(); spin(.6); os.path.exists("/tmp/pressed") and os.unlink("/tmp/pressed")
mine = next(q for q in w.binds if q.ident == b.ident)
QTimer.singleShot(900, lambda: x.press(125, 42, 35)); w.change(mine); spin(.5)
check(mine.keys == ["<Shift><Super>h"], f"changed by pressing keys: {mine.keys}")
x.press(125, 42, 35); spin(1); check(os.path.exists("/tmp/pressed"), "the new keys work")
win = next(q for q in w.binds if q.ident == ("xfwm4", "close_window_key")); print("   close:", win.keys, win.usual)
d.set(win, ["<Super>q"]); now = next(q for q in d.load() if q.ident == win.ident); check(now.keys == ["<Super>q"], f"a window keybind changes: {now.keys}")
d.forget(mine); check(len([q for q in d.load() if q.keys]) == before, "nothing else changed")
sys.exit(bool(bad))
P
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "$bad WRONG"; kill %1 %2 %3; exit $bad
T
chmod 1777 /tmp; chmod 755 /tmp/*.py /tmp/go.sh; timeout -k 3 200 su t -c "dbus-run-session bash /tmp/go.sh" >/tmp/out 2>&1; c=$?; grep -vE "dbus-daemon|^$" /tmp/out; exit $c
