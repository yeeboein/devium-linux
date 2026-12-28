#!/bin/bash
# Growing icons on real KDE (KWin on a pretend screen, in a container): on KDE's own panel and on the Magnify dock, does the
# icon grow out of the panel under the mouse, does everything go back, does the panel keep its height, and are there no errors?
if [[ ${1:-} != go ]]; then
    pacman -Syu --noconfirm --needed kwin plasma-workspace plasma-desktop layer-shell-qt xorg-xwayland xorg-server-xvfb xdotool imagemagick python-pyqt6 noto-fonts breeze konsole dolphin >/tmp/pac 2>&1 || { tail -5 /tmp/pac; exit 1; }
    R=/repo/profile/airootfs/usr
    ln -s $R/lib/devium /usr/lib/devium; ln -s $R/share/devium /usr/share/devium; ln -s $R/local/bin/devium-* /usr/local/bin/
    for w in $R/share/plasma/plasmoids/org.devium.*; do ln -s "$w" /usr/share/plasma/plasmoids/; done
    useradd -m t; pacman -Q plasma-workspace layer-shell-qt
    cp "$0" /tmp/magnify.sh; exec runuser -u t -- env -u DISPLAY bash /tmp/magnify.sh go
fi
export HOME=/home/t XDG_RUNTIME_DIR=/tmp/rt LANG=C.UTF-8 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1
export DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/rt/bus PATH=$PATH:/usr/lib/qt6/bin
mkdir -p -m700 $XDG_RUNTIME_DIR; cd; bad=0
js() { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$1"; }
mouse() { DISPLAY=:9 xdotool mousemove "$@"; }
picture() { DISPLAY=:9 import -window root "/tmp/$1.png"; }
different() { compare -metric AE "/tmp/$1.png[$3]" "/tmp/$2.png[$3]" null: 2>&1 | awk '{printf "%d", $1}'; }      # pixels, in that part
say() { echo "$2"; [[ $1 == 0 ]] || { echo "   ^^^ WRONG"; bad=1; }; }
try() {      # NAME: hover the first app on the panel at the bottom
    mouse 800 200; sleep 1.5; picture rest
    local p at strip up back
    p=$(js "panels().forEach(function(p){ if (p.location=='bottom') print(p.height + ' ' + p.widgets('org.devium.growing').length); })")
    # the first app: found by its place next to the start button, which is where the panel's first pixels are
    at=$(python3 -B - <<'P'
import subprocess
row = subprocess.run(["convert", "/tmp/rest.png[1600x1+0+868]", "-colorspace", "Gray", "-depth", "8", "gray:-"], capture_output=True).stdout
wall = subprocess.run(["convert", "/tmp/rest.png[1600x1+0+780]", "-colorspace", "Gray", "-depth", "8", "gray:-"], capture_output=True).stdout
print(next((x for x in range(1600) if abs(row[x] - wall[x]) > 12), 0))
P
)
    strip="1600x24+0+$((900 - ${p%% *} - 24 - ${2:-0}))"
    mouse $((at + ${3:-70})) 860; sleep .1; mouse $((at + ${3:-70} + 6)) 864; sleep 1.5; picture grown
    mouse 800 200; sleep 1.5; picture after
    up=$(different rest grown "$strip"); back=$(different rest after "$strip")
    say $((up < 150)) "$1: panel ${p% *} high, starts at $at, $up pixels changed above it under the mouse"
    say $((back > 60)) "$1: $back pixels still different after the mouse left"
}
Xvfb :9 -screen 0 1600x900x24 >/dev/null 2>&1 & sleep 1
dbus-daemon --session --address=$DBUS_SESSION_BUS_ADDRESS --fork
DISPLAY=:9 kwin_wayland --x11-display :9 --width 1600 --height 900 --socket wayland-5 --no-lockscreen >/tmp/kwin.log 2>&1 & sleep 4
kill -0 $! 2>/dev/null && [[ -S $XDG_RUNTIME_DIR/wayland-5 ]] || { echo "KWin did not start"; tail -20 /tmp/kwin.log; DISPLAY=:9 xdotool getmouselocation; exit 1; }
export WAYLAND_DISPLAY=wayland-5 QT_QPA_PLATFORM=wayland XDG_SESSION_TYPE=wayland; dbus-update-activation-environment --all 2>/dev/null
"$(find /usr/lib /usr/libexec -name kactivitymanagerd -type f 2>/dev/null | head -1)" >/dev/null 2>&1 & sleep 1
plasmashell --no-respawn >/tmp/plasma.log 2>&1 &
for _ in $(seq 30); do sleep 1; [[ $(js 'print(panels().length)' 2>/dev/null) == [1-9]* ]] && break; done; sleep 3
js "desktops().forEach(function(d){ d.wallpaperPlugin='org.kde.color'; d.currentConfigGroup=['Wallpaper','org.kde.color','General']; d.writeConfig('Color','200,60,60'); });
    panels().forEach(function(p){ p.floating=false; p.widgets('org.kde.plasma.icontasks').forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('launchers','applications:org.kde.konsole.desktop,applications:org.kde.dolphin.desktop'); w.reloadConfig(); }); });"
high=$(js "panels().forEach(function(p){ if (p.location=='bottom') print(p.height); })")
devium-dock grow on; say $? "devium-dock grow on"; sleep 2
try "KDE's own panel" 0 70
[[ $(js "panels().forEach(function(p){ if (p.location=='bottom') print(p.height); })") == "$high" ]]; say $? "KDE's own panel is as high as before ($high)"
devium-dock grow off; sleep 1; [[ $(js "panels().forEach(function(p){ print(p.widgets('org.devium.growing').length); })") == 0 ]]; say $? "off takes it away"
devium-dock magnify --hiding=none; say $? "the Magnify dock"; sleep 4; try "Magnify" 16 110
errors=$(grep -a "devium.growing" /tmp/plasma.log | sort | uniq -c); [[ -z $errors ]]; say $? "errors: ${errors:-none}"
grep -a "layershell\|LayerShell" /tmp/plasma.log | head -3
[[ $bad == 0 ]] && echo "ALL GOOD" || { echo "NOT GOOD"; tail -15 /tmp/plasma.log; }
exit $bad
