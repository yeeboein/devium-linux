#!/bin/bash
# Growing icons on real KDE (KWin on a screen that isn't there, in a container): on KDE's own panel and on the Magnify dock, does
# the icon under the mouse grow in a window over the panel, does it all go back, also while the panel is edited, does the panel
# keep its height, and are there no errors? Pictures need a graphics card, so KWin and the widget say where everything is.
if [[ ${1:-} != go ]]; then
    pacman -Syu --noconfirm --needed kwin plasma-workspace plasma-desktop layer-shell-qt mesa xorg-xwayland python-pyqt6 python-gobject noto-fonts breeze konsole dolphin >/tmp/pac 2>&1 || { tail -5 /tmp/pac; exit 1; }
    R=/repo/profile/airootfs/usr
    ln -s $R/lib/devium /usr/lib/devium; ln -s $R/share/devium /usr/share/devium; ln -s $R/local/bin/devium-* /usr/local/bin/
    for w in $R/share/plasma/plasmoids/org.devium.*; do ln -s "$w" /usr/share/plasma/plasmoids/; done
    useradd -m t; pacman -Q plasma-workspace layer-shell-qt
    cp "$0" /tmp/magnify.sh; chmod a+rw /dev/dri/* 2>/dev/null; exec runuser -u t -- bash /tmp/magnify.sh go
fi
export HOME=/home/t XDG_RUNTIME_DIR=/tmp/rt LANG=C.UTF-8 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1
export DBUS_SESSION_BUS_ADDRESS=unix:path=/tmp/rt/bus PATH=$PATH:/usr/lib/qt6/bin
mkdir -p -m700 $XDG_RUNTIME_DIR; cd; bad=0
say() { echo "$2"; [[ $1 == 0 ]] || { echo "   ^^^ WRONG"; bad=1; }; }
js() { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$1"; }
mouse() { echo "$@" >&7; sleep .4; }
height() { js "panels().forEach(function(p){ if (p.location=='bottom') print(p.height); })"; }
edit() { busctl --user set-property org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell editMode b "$1"; sleep 2; }

# the widget as it is, plus a line in the log that says what it does
mkdir -p ~/say/plasma/plasmoids; cp -rL /usr/share/plasma/plasmoids/org.devium.growing ~/say/plasma/plasmoids/
sed -i 's/^    Component { id: hider; Scale {} }/&\n    Timer { interval: 250; running: true; repeat: true; onTriggered: { if (root.row \&\& ++root.told === 10) root.tell(root.row, 0); console.warn("NOW", JSON.stringify({works: root.works, shown: big.visible, hidden: root.icons.filter(i => i.hide.xScale === 0).length, first: root.icons.length > 1 ? root.icons[1].icon.mapToGlobal(root.icons[1].icon.width \/ 2, root.icons[1].icon.height \/ 2) : null, name: root.nameOf(root.under), grown: big.icons.map(i => Math.round(i.size + i.more * i.near * root.amount) + "\/" + Math.round(i.size)), panel: root.panel ? [root.panel.width, root.panel.height] : null})) } }\n    property int told: 0\n    function tell(i, d) { console.warn("TREE", " ".repeat(d) + i.toString().replace(\/\\(0x.*\/, "") + " " + Math.round(i.width) + "x" + Math.round(i.height) + (i.visible ? "" : " hidden") + (i.source !== undefined ? " source " + i.source : "")); if (d < 14) for (const c of i.children) tell(c, d + 1) }/' ~/say/plasma/plasmoids/org.devium.growing/contents/ui/main.qml
now() { grep -a "NOW" /tmp/plasma.log | tail -1 | sed 's/.*NOW //'; }
part() { python3 -c 'import json, sys; v = json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$(now)" "$1"; }
cat > /tmp/where.js <<'J'
workspace.windowList().forEach(function(w) { if (String(w.resourceClass).indexOf("plasmashell") >= 0 && !w.desktopWindow && w.height > 20) print("WHERE " + (w.dock ? "panel " : "over ") + [w.frameGeometry.x, w.frameGeometry.y, w.frameGeometry.width, w.frameGeometry.height].map(Math.round).join(" ")); });
J
where() {      # every panel and every window over it, as KWin sees them
    local n; n=$(wc -l < /tmp/kwin.log); qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript w >/dev/null
    qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/where.js w >/dev/null; qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start; sleep .5
    tail -n +$((n + 1)) /tmp/kwin.log | grep -a WHERE | sed 's/.*WHERE //' | sort -u
}
try() {      # NAME: point at the first app on the panel at the bottom
    mouse 800 200 802 200; sleep 1.2
    say "$(part 'int(not (v["works"] and not v["shown"] and v["hidden"] == 0))')" "$1, at rest: $(now)"
    local x y; read -r x y < <(part 'str(round(v["first"]["x"])) + " " + str(round(v["first"]["y"]))')
    mouse $((x + 8)) "$y" "$x" "$y"; sleep 1
    say "$(part 'int(not (v["shown"] and v["hidden"] > 0 and any(int(g.split("/")[0]) > 1.4 * int(g.split("/")[1]) for g in v["grown"])))')" "$1, mouse on the first app: $(now)"
    where > /tmp/where; cat /tmp/where
    python3 - <<'P'
rows = [line.split() for line in open("/tmp/where")]
panel = next([int(n) for n in r[1:]] for r in rows if r[0] == "panel")
over = [[int(n) for n in r[1:]] for r in rows if r[0] == "over"]
good = any(o[1] + o[3] == panel[1] + panel[3] and o[3] == panel[3] + 72 and abs(o[0] + o[2] / 2 - panel[0] - panel[2] / 2) < 2 for o in over)
raise SystemExit(not good)
P
    say $? "$1: KWin put the window with the icons right over the panel"
    mouse 800 200 802 200; sleep 1.2
    say "$(part 'int(not (not v["shown"] and v["hidden"] == 0))')" "$1, mouse gone: $(now)"
    edit true; mouse $((x + 8)) "$y" "$x" "$y"; sleep 1
    say "$(part 'int(v["works"] or v["shown"] or v["hidden"] > 0)')" "$1, while editing the panel: $(now)"
    edit false; mouse 800 200 802 200
}

rm -f $XDG_RUNTIME_DIR/bus; dbus-daemon --session --address=$DBUS_SESSION_BUS_ADDRESS --fork
QT_LOGGING_RULES="kwin_scripting.debug=true;js.debug=true" kwin_wayland --virtual --width 1600 --height 900 --socket wayland-5 --no-lockscreen >/tmp/kwin.log 2>&1 & sleep 4
kill -0 $! 2>/dev/null && [[ -S $XDG_RUNTIME_DIR/wayland-5 ]] || { echo "KWin did not start"; tail -20 /tmp/kwin.log; exit 1; }
qdbus6 org.kde.KWin /KWin supportInformation | grep -i "^Compositing Type\|OpenGL renderer"
export WAYLAND_DISPLAY=wayland-5 QT_QPA_PLATFORM=wayland XDG_SESSION_TYPE=wayland; dbus-update-activation-environment --all 2>/dev/null
"$(find /usr/lib /usr/libexec -name kactivitymanagerd -type f 2>/dev/null | head -1)" >/dev/null 2>&1 & sleep 1
XDG_DATA_DIRS=$HOME/say:/usr/local/share:/usr/share plasmashell --no-respawn >/tmp/plasma.log 2>&1 &
for _ in $(seq 30); do sleep 1; [[ $(js 'print(panels().length)' 2>/dev/null) == [1-9]* ]] && break; done; sleep 3
js "panels().forEach(function(p){ p.widgets('org.kde.plasma.icontasks').forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('launchers',['applications:org.kde.konsole.desktop','applications:org.kde.dolphin.desktop']); w.reloadConfig(); }); });"
rm -f /tmp/mouse; mkfifo /tmp/mouse; python3 -B /repo/tools/test/kde_mouse.py </tmp/mouse >/tmp/mouse.log 2>&1 & exec 7>/tmp/mouse; sleep 1; grep -q ready /tmp/mouse.log || cat /tmp/mouse.log
high=$(height)
devium-dock grow on; say $? "devium-dock grow on"; sleep 2
try "KDE's own panel"
[[ -n $high && $(height) == "$high" ]]; say $? "KDE's own panel is as high as before ($high)"
devium-dock grow off; sleep 1; [[ $(js "panels().forEach(function(p){ print(p.widgets('org.devium.growing').length); })") == 0 ]]; say $? "off takes it away"
devium-dock magnify --hiding=none; say $? "the Magnify dock"; sleep 4; try "Magnify"
errors=$(grep -a "devium.growing" /tmp/plasma.log | grep -v 'NOW\|TREE' | sort | uniq -c); [[ -z $errors ]]; say $? "errors: ${errors:-none}"
[[ $bad == 0 ]] && echo "ALL GOOD" || { echo "NOT GOOD"; grep -a TREE /tmp/plasma.log | sed "s/.*TREE //" | head -150; js "panels().forEach(function(p){ print(p.location + ' ' + p.height + ' ' + p.widgets().map(function(w){ return w.type; }).join(' ') + ' | '); })"; cat ~/.config/devium/dock.js | head -60; grep -av "NOW\|TREE\|PipeWire\|udisks" /tmp/plasma.log | tail -12; }
exit $bad
