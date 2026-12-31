#!/bin/bash
# KDE on a screen that isn't there (KWin and Plasma in a container), for magnify.sh and dock.sh. Used with "source": it runs the test
# again as a normal user; then "kde" starts it, "mouse X Y ..." moves the mouse and "mouse left" clicks, "js" runs a Plasma script.
if [[ ${1:-} != go ]]; then
    pacman -Syu --noconfirm --needed kwin plasma-workspace plasma-desktop layer-shell-qt mesa xorg-xwayland python-pyqt6 python-gobject python-pillow noto-fonts breeze konsole dolphin plasma-pa kpipewire pipewire wireplumber >/tmp/pac 2>&1 || { tail -5 /tmp/pac; exit 1; }
    R=/repo/profile/airootfs/usr
    ln -s $R/lib/devium /usr/lib/devium; ln -s $R/share/devium /usr/share/devium; ln -s $R/local/bin/devium-* /usr/local/bin/
    for w in $R/share/plasma/plasmoids/org.devium.*; do ln -s "$w" /usr/share/plasma/plasmoids/; done
    mkdir -p /usr/lib/qt6/qml/org; [[ -e /usr/lib/qt6/qml/org/devium ]] || ln -s $R/lib/qt6/qml/org/devium /usr/lib/qt6/qml/org/devium
    mkdir -p /usr/share/kwin/effects; for w in $R/share/kwin/effects/*; do ln -s "$w" /usr/share/kwin/effects/; done
    useradd -m t; echo t:letmein | chpasswd; pacman -Q plasma-workspace layer-shell-qt
    cp "$0" /tmp/test.sh; chmod a+rw /dev/dri/* 2>/dev/null; exec runuser -u t -- bash /tmp/test.sh go
fi
export HOME=/home/t XDG_RUNTIME_DIR=/tmp/rt LANG=C.UTF-8 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1
export DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/rt/bus PATH=$PATH:/usr/lib/qt6/bin
mkdir -p -m700 $XDG_RUNTIME_DIR; cd; bad=0
say() { echo "$2"; [[ $1 == 0 ]] || { echo "   ^^^ WRONG"; bad=1; }; }
js() { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$1"; }
mouse() { echo "$@" >&7; sleep .4; }
height() { js "panels().forEach(function(p){ if (p.location=='bottom') print(p.height); })"; }
edit() { busctl --user set-property org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell editMode b "$1"; sleep 2; }

cat > /tmp/where.js <<'J'
workspace.windowList().forEach(function(w) { if (String(w.resourceClass).indexOf("plasmashell") >= 0 && !w.desktopWindow && w.height > 20) print("WHERE " + (w.dock ? "panel " : "other ") + [w.frameGeometry.x, w.frameGeometry.y, w.frameGeometry.width, w.frameGeometry.height].map(Math.round).join(" ")); });
J
where() {      # every panel and every window over it, as KWin sees them
    local n; n=$(wc -l < /tmp/kwin.log); qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript w >/dev/null
    qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/where.js w >/dev/null; qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start; sleep .5
    tail -n +$((n + 1)) /tmp/kwin.log | grep -a WHERE | sed 's/.*WHERE //' | sort -u
}
kde() {
rm -f $XDG_RUNTIME_DIR/bus; dbus-daemon --session --address=$DBUS_SESSION_BUS_ADDRESS --fork
KWIN_EFFECTS_FORCE_ANIMATIONS=1 QT_LOGGING_RULES="kwin_scripting.debug=true;js.debug=true" kwin_wayland --virtual --width 1600 --height 900 --socket wayland-5 --no-lockscreen >/tmp/kwin.log 2>&1 & sleep 4
kill -0 $! 2>/dev/null && [[ -S $XDG_RUNTIME_DIR/wayland-5 ]] || { echo "KWin did not start"; tail -20 /tmp/kwin.log; exit 1; }
qdbus6 org.kde.KWin /KWin supportInformation | grep -i "^Compositing Type\|OpenGL renderer"
export WAYLAND_DISPLAY=wayland-5 QT_QPA_PLATFORM=wayland XDG_SESSION_TYPE=wayland; dbus-update-activation-environment --all 2>/dev/null
"$(find /usr/lib /usr/libexec -name kactivitymanagerd -type f 2>/dev/null | head -1)" >/dev/null 2>&1 & sleep 1
XDG_DATA_DIRS=$HOME/say:/usr/local/share:/usr/share plasmashell --no-respawn >/tmp/plasma.log 2>&1 &
for _ in $(seq 30); do sleep 1; [[ $(js 'print(panels().length)' 2>/dev/null) == [1-9]* ]] && break; done; sleep 3
rm -f /tmp/mouse; mkfifo /tmp/mouse; python3 -B /repo/tools/test/kde_mouse.py </tmp/mouse >/tmp/mouse.log 2>&1 & exec 7>/tmp/mouse; sleep 1; grep -q ready /tmp/mouse.log || cat /tmp/mouse.log
}
