#!/bin/bash
# Icons of your own on the dock: every way to get one there, in every shape. Does it still grow, and do the ones next to it?
# Works with the dock of gamma6 and with the two widgets of gamma5.5 (see the workflow).
source /repo/tools/test/kde-screen.sh
export XDG_DATA_DIRS=$HOME/say:/usr/local/share:/usr/share      # as Plasma has it: KDE keeps one list of apps for each
P=org.devium.dock; F=Dock.qml; [[ -d /usr/share/plasma/plasmoids/$P ]] || { P=org.devium.growing; F=main.qml; }
[[ ${PART:-} == icons3 ]] && { P=org.devium.growing; F=main.qml; }      # KDE's own panel, with KDE's own list of apps
mkdir -p ~/say/plasma/plasmoids; cp -rL /usr/share/plasma/plasmoids/$P ~/say/plasma/plasmoids/
python3 - ~/say/plasma/plasmoids/$P/contents/ui/$F $P <<'E2'
import sys
f, p = sys.argv[1:]
s = open(f).read().rstrip()
me = "dock" if p.endswith("dock") else "root"
old = """root.icons.map(i => { if (i.copy) return one(plug(i.icon), i.icon, big.shown ? i.copy.children[0] : null, i)
            const on = big.icons.findIndex(b => b.of.item === i.item), c = on < 0 ? null : big.contentItem.children.find(x => x.index === on)
            return one(plug(i.icon), i.icon, c ? c.children[0] : null) })"""
new = """[...Array.from({length: apps.count}, (_, i) => apps.itemAt(i)).filter(c => c).map(c => one("app", c.flat.children[0], big.shown ? c.face.children[0] : null)),
            ...dock.friends.map(f => one(plug(f.icon), f.icon, big.shown ? f.face.children[0] : null))]"""
open(f, "w").write(s[:-1] + """
    Timer { interval: 200; running: true; repeat: true; onTriggered: {
        const win = ME.Window.window
        const plug = i => { while (i) { if (i.applet && i.applet.plasmoid) return i.applet.plasmoid.pluginName.split(".").pop(); i = i.parent } return "?" }
        const one = (kind, small, large, i) => { const p = i ? ME.placeOf(i) : small.mapToItem(null, small.width / 2, small.height / 2)      // a hidden one has no width: only placeOf knows
            const s = Math.max(small.paintedWidth || 0, small.paintedHeight || 0), b = large ? Math.max(large.paintedWidth || 0, large.paintedHeight || 0) * large.scale : 0
            return {kind: kind, at: [Math.round(p.x), Math.round(p.y)], win: [win.width, win.height], near: 0, small: Math.round(s), big: Math.round(b), src: String(small.source).slice(-40), shows: large ? String(large.source).slice(-40) : "",
                    long: Math.round(small.paintedWidth || 0), up: large ? Math.round(large.mapToItem(null, large.width / 2, 0).y) : 0} }
        try { console.log("NOW " + JSON.stringify(ALL.map((i, n, all) => { i.near = Math.min(...all.filter(o => o !== i).map(o => Math.hypot(o.at[0] - i.at[0], o.at[1] - i.at[1]))); return i }))) } catch (e) { console.log("NOW [] " + e) }
    } }
}
""".replace("ME", me).replace("ALL", old if me == "root" else new))
E2
mkdir -p /tmp/shots; pic() { python3 -B /repo/tools/test/kde_picture.py "/tmp/shots/$1.png" 2>/tmp/pic.log || head -c 600 /tmp/pic.log; }
now() { grep -a "NOW" /tmp/plasma.log | tail -1 | sed 's/.*NOW //'; }
part() { python3 -c 'import json, sys; v = json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$(now)" "$1" 2>/dev/null; }
away() { mouse 800 200 802 200; sleep .5; }
grows() {      # NAME KIND [which one] [FILE it has to show]: point at it, is it bigger? And the one next to it, if there is one close by?
    local n=${3:-0} x y w h X Y me; me="[i for i in v if i['kind'] == '$2'][$n]"; away; mouse 700 880 702 880; sleep .4
    read -r x y w h < <(part "' '.join(map(str, $me['at'] + $me['win']))")
    [[ $x ]] || { say 1 "$1: the dock doesn't know it"; echo "   $(now)"; pic "$1"; away; return; }
    read -r X Y < <(where | sed -n "s/^panel //p" | awk -v w="$w" -v h="$h" '($3 - w) ^ 2 < 9 && ($4 - h) ^ 2 < 9 {print int($1), int($2)}')      # where that panel is, as KWin has it
    [[ $X ]] || { say 1 "$1: no panel of $w x $h"; where; return; }
    x=$((X + x)) y=$((Y + y)); last="$x $y, panel at $X $Y; then: $(now | cut -c1-10)"; mouse $((x + 5)) "$y" "$x" "$y"; sleep .8; pic "$1"; last="${last% then:*} pointing: $(now | cut -c1-1200)"
    [[ $(part "$me['big'] > 1.15 * $me['small'] > 10 and $me['big'] / $me['small'] >= max(i['big'] / max(1, i['small']) for i in v) - .02 and ($me['near'] > 66 or $me['long'] > 100 or sum(i['big'] > 1.03 * i['small'] for i in v) > 1) and '${4:-}' in $me['shows']") == True ]]; local r=$?
    say $r "$1: grows, and so do the ones next to it"; [[ $r == 0 ]] || echo "   mouse $x $y  $(now)"; away
}
extras() { python3 - "$1" <<'E2'
import json, sys
sys.path.insert(0, "/usr/lib/devium")
import devium_dock as d
v = json.loads(sys.argv[1])
if hasattr(d, "save_extras"):
    d.save_extras(**v)
else:
    import look_studio
    look_studio.save_part("dock_extras", d.clean_extras(dict(d.extras(), **v)))
d.apply_extras()
E2
}
QT_QPA_PLATFORM=offscreen python3 - <<'E2'
import os
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter
a = QGuiApplication([]); os.makedirs("/tmp/my icons", exist_ok=True)
for name, w, h in (("small", 24, 24), ("square", 256, 256), ("wide", 400, 120), ("tall", 120, 400), ("huge", 3000, 3000)):
    i = QImage(w, h, QImage.Format.Format_ARGB32); i.fill(0); p = QPainter(i); p.setBrush(QColor("#e33")); p.drawEllipse(0, 0, w - 1, h - 1); p.end(); i.save(f"/tmp/my icons/{name}.png")
i.convertToFormat(QImage.Format.Format_RGB32).save("/tmp/my icons/photo #1.jpg")
open("/tmp/my icons/line.svg", "w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="30" fill="#3a3"/></svg>')
E2
kde
[[ ${PART:-} == icons3 ]] && n=0 || n=1; devium-dock $n; sleep 3; devium-dock grow on; sleep 2
js "panels().forEach(function(p){ ['org.devium.dock', 'org.kde.plasma.icontasks'].forEach(function(t){ p.widgets(t).forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('launchers',['applications:org.kde.konsole.desktop','applications:org.kde.dolphin.desktop','applications:systemsettings.desktop']); w.reloadConfig(); }); }); });" >/dev/null; sleep 3
[[ ${PART:-} == icons3 ]] && away
app=app; [[ $P == *growing ]] && app=icontasks
grows a-normal-app $app 1; grows a-normal-start kickoff
if [[ ${PART:-icons1} == icons[13] ]]; then      # the start button's picture, picked in Devium Tools and in KDE
for f in small square wide tall huge line.svg "photo #1.jpg"; do
    [[ $f == *.* ]] || f+=.png; extras "{\"start\": \"/tmp/my icons/$f\"}"; sleep 2.5; n=${f%%[. ]*}; grows "b-start-$n" kickoff 0 "${f##*/}"; grows "b-start-$n-app" $app 0
done
js "panels().forEach(function(p){ p.widgets('org.kde.plasma.kickoff').forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('icon','file:///tmp/my%20icons/square.png'); w.reloadConfig(); }); });" >/dev/null; sleep 2; grows b-start-by-KDE kickoff
if [[ $P == *dock ]]; then for side in left top right; do extras "{\"edge\": \"$side\", \"start\": \"/tmp/my icons/wide.png\"}"; sleep 7; pic "b-side-$side-rest"; echo "   $side, at rest: $(where | tr "\n" " ") $(now | cut -c1-900)"; grows "b-side-$side" kickoff 0 wide.png; echo "   mouse was at $last"; done; fi
elif [[ $PART == icons2 ]]; then
i=0; for f in small square wide tall line.svg; do      # an app's icon
    [[ $f == *.* ]] || f+=.png; python3 - "/tmp/my icons/$f" $((i++ % 2)) <<'E2'
import json, os, sys
c = os.path.expanduser("~/.config/devium"); os.makedirs(c, exist_ok=True)
sys.path.insert(0, "/usr/lib/devium")
import devium_icons as d
json.dump({"org.kde.dolphin.desktop": {"picture": sys.argv[1], "tile": sys.argv[2] == "1"}}, open(d.APP_ICONS, "w"))
E2
    python3 /usr/lib/devium/devium_icons.py apps; sleep 4; n=${f%%.*}; grep -q "^Icon=/" ~/.local/share/applications/org.kde.dolphin.desktop; say $? "c-app-$n: has its new icon"; grows "c-app-$n" $app 1; grows "c-app-$n-next" $app 0
done
# picked in KDE's own menu editor: any file, as it is
mkdir -p ~/.local/share/applications; for f in small wide tall huge; do
    printf '[Desktop Entry]\nType=Application\nName=Files\nExec=dolphin %%u\nIcon=/tmp/my icons/%s.png\n' $f > ~/.local/share/applications/org.kde.dolphin.desktop; kbuildsycoca6 >/dev/null 2>&1; sleep 3; grows "d-menu-editor-$f" $app 1
done
# an app or a file dragged onto the panel: KDE makes a widget of it
printf '[Desktop Entry]\nType=Application\nName=My game\nExec=true\nIcon=/tmp/my icons/square.png\n' > ~/game.desktop; chmod +x ~/game.desktop
js "panels().forEach(function(p){ if (!p.widgets('org.kde.plasma.kickoff').length) return; var w = p.addWidget('org.kde.plasma.icon'); w.writeConfig('url', 'file:///home/t/game.desktop'); w.reloadConfig(); });" >/dev/null; sleep 3; grows e-dragged-on-the-panel icon; grows e-dragged-app $app 1
extras '{"pic": "/tmp/my icons/square.png"}' 2>/dev/null; sleep 4; [[ $P == *growing ]] || { grows f-your-picture dockpic; extras '{"pic": "/tmp/my icons/wide.png"}'; sleep 3; grows f-your-picture-wide dockpic; }
fi
errors=$(grep -a "$P" /tmp/plasma.log | grep -v 'NOW\|XF86' | sort | uniq -c); echo "errors: ${errors:-none}"
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "NOT GOOD"
python3 -c 'import base64, glob, os
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QRect
from PyQt6.QtGui import QImage
for f in sorted(glob.glob("/tmp/shots/*.png")):
    b = QByteArray(); io = QBuffer(b); io.open(QIODevice.OpenModeFlag.WriteOnly); i = QImage(f); i.copy(QRect(0, 200, 300, 500) if "side-left" in f else QRect(1300, 200, 300, 500) if "side-right" in f else QRect(400, 0, 800, 170) if "side-top" in f else QRect(0 if os.environ.get("PART") == "icons3" else 400, i.height() - 170, 800, 170)).save(io, "JPG", 85)
    print("@@", os.path.basename(f)[:-4]); print(base64.b64encode(bytes(b)).decode())'
exit $bad
