#!/bin/bash
# The Devium dock (org.devium.dock) on real KDE: does it open and hide apps, grow, show names and window pictures, open its menu, let
# you drag, hold still while the panel is edited, and work on every side? And do docks go away the way you picked?
source /repo/tools/test/kde-screen.sh
mkdir -p ~/say/plasma/plasmoids; cp -rL /usr/share/plasma/plasmoids/org.devium.dock ~/say/plasma/plasmoids/
# the widget as it is, plus a line in the log that says what it does
python3 - <<'P'
import os
f = os.path.expanduser("~/say/plasma/plasmoids/org.devium.dock/contents/ui/Dock.qml")
s = open(f).read().rstrip()
assert s.endswith("}")
open(f, "w").write(s[:-1] + r'''
    Timer { interval: 200; running: true; repeat: true; onTriggered: {
        const at = i => { const c = apps.itemAt(i), p = c.mapToItem(null, c.width / 2, c.height / 2); return [Math.round((dock.Window.window ? dock.Window.window.x : 0) + p.x), Math.round((dock.Window.window ? dock.Window.window.y : 0) + p.y)] }
        const all = Array.from({length: apps.count}, (_, i) => i).filter(i => apps.itemAt(i))
        console.log("NOW " + JSON.stringify({works: dock.works, amount: dock.amount, shown: big.shown, lifted: big.lifted, dragging: dock.dragging, busy: dock.busy, icon: dock.icon, full: dock.full,
            at: all.map(at), says: all.map(i => apps.itemAt(i).says), open: all.map(i => apps.itemAt(i).open), active: all.map(i => apps.itemAt(i).active), small: all.map(i => !!apps.itemAt(i).model.IsMinimized),
            now: all.map(i => Math.round(apps.itemAt(i).face.now)), name: dock.under && dock.under.of ? dock.under.of.says : "", preview: preview.visible ? preview.list.length : 0,
            friends: dock.friends.length, backend: !!dock.backend, status: (() => { try { return Plasmoid.containment.status } catch (e) { return String(e) } })(), badges: !!dock.counterOf, pins: Array.from(dock.tasks.launcherList)}))
    } }
}
''')
P
mkdir -p /tmp/shots; pic() { python3 -B /repo/tools/test/kde_picture.py "/tmp/shots/$1.png" 2>/tmp/pic.log || head -c 600 /tmp/pic.log; }
now() { grep -a "NOW" /tmp/plasma.log | tail -1 | sed 's/.*NOW //'; }
part() { python3 -c 'import json, sys; v = json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$(now)" "$1" 2>/dev/null; }
is() { sleep "${3:-1}"; [[ $(part "$2") == True ]]; local r=$?; say $r "$1"; [[ $r == 0 ]] || now; }      # NAME CONDITION [SECONDS]
spot() { part "' '.join(map(str, v['at'][$1]))"; }
to() { local x y; read -r x y < <(spot "$1"); mouse $((x + 6)) "$y" "$x" "$y"; }
away() { mouse 800 200 802 200; }

pacman -Q pipewire >/dev/null && { pipewire >/dev/null 2>&1 & sleep .3; wireplumber >/dev/null 2>&1 & }      # KDE sends the small window pictures through it
export KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1
mkdir -p ~/.config; printf '[General]\nconfirmClose=false\n' > ~/.config/konsolerc
kde
devium-dock 1; say $? "a dock style"; sleep 4
js "panels().forEach(function(p){ p.widgets('org.devium.dock').forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('launchers',['applications:org.kde.konsole.desktop','applications:org.kde.dolphin.desktop','applications:org.kde.nothere.desktop']); w.reloadConfig(); }); });" >/dev/null
devium-dock grow on; sleep 3; high=$(height)
[[ $(js "panels().forEach(function(p){ p.widgets().forEach(function(w){ print(w.type + ' '); }); })") != *icontasks* ]]; say $? "only our own widget: $(js "panels().forEach(function(p){ p.widgets().forEach(function(w){ print(w.type + ' '); }); })" | tr '\n' ' ')"
# three parts that run next to each other (PART: use, places or styles)
away; is "three pinned apps, at rest" 'len(v["at"]) == 3 and v["works"] and not v["shown"]'; now; pic 1-rest
to 1; is "the icon under the mouse grows" 'v["lifted"] and v["now"][1] > 1.25 * v["icon"] and v["name"] == "Dolphin"'; pic 2-grown
to 2; is "an app that isn't there has a nice name" 'v["name"] == "Nothere"'
away; is "and goes back" 'not v["shown"] and not v["lifted"]'
if [[ ${PART:-use} == use ]]; then
to 0; mouse left; is "a click opens the app" 'v["open"][0] and v["active"][0]' 6; pic 3-open
to 0; is "pictures of its windows" 'v["preview"] == 1' 2; pic 4-window-pictures
mouse left; is "another click hides it" 'v["small"][0]' 2
mouse left; is "and shows it again" 'not v["small"][0] and v["active"][0]' 2
mouse middle; is "the middle button opens a second window" 'v["open"][0]' 5; away; sleep 1; to 0; is "two pictures" 'v["preview"] == 2' 2; pic 5-two-windows
mouse right; is "the menu" 'v["busy"]' 2; pic 6-menu
away; mouse left; is "the menu is gone" 'not v["busy"]' 2
read -r x y < <(spot 0); read -r a b < <(spot 1); mouse "$x" "$y"; mouse down; mouse $((x + 20)) "$y" $((a + 4)) "$b" $((a + 6)) "$b"; pic 7-dragging; mouse up
is "drag to another place" 'v["pins"][0].endswith("dolphin.desktop") and v["dragging"] == -1' 2
read -r x y < <(spot 2); mouse "$x" "$y"; mouse down; mouse "$x" $((y - 40)) "$x" $((y - 260)) "$x" $((y - 300)); mouse up; is "drag off the dock: gone" 'len(v["pins"]) == 2' 2
[[ $(js "panels().forEach(function(p){ p.widgets('org.devium.dock').forEach(function(w){ w.currentConfigGroup=['General']; print(w.readConfig('launchers')); }); })") != *nothere* ]]; say $? "and it stays gone"
edit true; to 0; is "still while the panel is edited" 'not v["works"] and not v["shown"]' 2; pic 8-editing; edit false
away; [[ $(height) == "$high" ]]; say $? "the dock is as high as before ($high)"
devium-dock grow off; to 0; is "doesn't grow when that is off" 'not v["works"] and not v["busy"] and not v["shown"]' 2; devium-dock grow on; away; sleep 1
fi
extras() { devium-dock-extras "$1"; }
devium-dock-extras() { python3 - "$1" <<'P'
import json, sys
sys.path.insert(0, "/usr/lib/devium")
import devium_dock as d
d.save_extras(**json.loads(sys.argv[1])); d.apply_extras()
P
}
if [[ ${PART:-places} == places ]]; then
for side in left top right; do extras "{\"edge\": \"$side\"}"; sleep 3; to 0; is "on the $side: grows" 'v["lifted"] and v["now"][0] > 1.25 * v["icon"] and v["icon"] >= 24' 1.5; pic "9-$side"; away; sleep .6; done
extras '{"edge": "bottom", "corner_tl": 100, "corner_tr": 0, "corner_bl": 0, "corner_br": 100, "hide": "autohide", "hide_anim": "shrink", "hide_ms": 1500, "show_ms": 1500}'; sleep 4
echo "hides: $(js "panels().forEach(function(p){ print(p.location + ' ' + p.hiding + ' '); })") effects: $(qdbus6 org.kde.KWin /Effects org.freedesktop.DBus.Properties.Get org.kde.kwin.Effects listOfEffects | tr ' ' '\n' | grep devium)"
[[ $(qdbus6 org.kde.KWin /Effects isEffectLoaded devium-dock-hide) == true && $(qdbus6 org.kde.KWin /Effects isEffectLoaded slidingpopups) == false ]]; say $? "our way of hiding is on, KDE's is off"
if ! where | grep -q "^panel -\|nothing"; then      # why does a panel stay? With and without our dock
    away; sleep 3; echo "   away: $(where | tr '\n' ',') $(now)"
    js "panels().forEach(function(p){ p.widgets('org.devium.dock').forEach(function(w){ w.remove(); }); })" >/dev/null; sleep 5; echo "   without the dock: $(where | tr '\n' ',')"
    js "panels().forEach(function(p){ p.widgets('org.kde.plasma.systemtray').forEach(function(w){ w.remove(); }); })" >/dev/null; sleep 5; echo "   and without the tray: $(where | tr '\n' ',')"
    js "panels().forEach(function(p){ p.widgets('org.devium.privacy').forEach(function(w){ w.remove(); }); })" >/dev/null; sleep 5; echo "   and without the dots: $(where | tr '\n' ',')"
    js "var p = new Panel; p.location = 'top'; p.height = 40; p.hiding = 'autohide'; p.addWidget('org.kde.plasma.digitalclock');" >/dev/null; sleep 6; echo "   a new one of KDE at the top: $(where | tr '\n' ',')"
    devium-dock 1 >/dev/null; sleep 5
fi
moving() { qdbus6 org.kde.KWin /Effects activeEffects | grep -q devium-dock-hide; }
for kind in shrink corner1 curtain pop; do
    extras "{\"hide_anim\": \"$kind\"}"; sleep 1
    mouse 800 880 800 899 801 899 800 899; sleep .5; moving; say $? "$kind: comes back"; pic "10-$kind-back"; sleep 2.5
    away; ok=1; for _ in $(seq 12); do sleep .15; moving && { ok=0; break; }; done; sleep .5; pic "10-$kind-away"; say $ok "$kind: goes away"; sleep 2
    moving && say 1 "$kind: it never ends"
    echo "   the dock is at: $(where | tr '\n' ',')"
done
extras '{"hide_anim": "kde", "hide": "none"}'; sleep 2
[[ $(qdbus6 org.kde.KWin /Effects isEffectLoaded devium-dock-hide) == false && $(qdbus6 org.kde.KWin /Effects isEffectLoaded slidingpopups) == true ]]; say $? "KDE's own way is back"
sleep 2; pic 11-corners; is "the icons are there after all that hiding" 'not v["lifted"] and not v["shown"]'
fi
if [[ ${PART:-styles} == styles ]]; then
# a dock from gamma5.5: KDE's list of apps with a second widget over it
js "panels().forEach(function(p){ p.widgets('org.devium.dock').forEach(function(w){ w.remove(); }); var t = p.addWidget('org.kde.plasma.icontasks'); t.currentConfigGroup=['General']; t.writeConfig('launchers',['applications:org.kde.dolphin.desktop','applications:org.kde.konsole.desktop']); p.addWidget('org.devium.growing'); });" >/dev/null
sleep 2; python3 /usr/lib/devium/devium_dock.py one-widget; say $? "an older dock is changed over"; sleep 4
is "with the same apps" 'len(v["pins"]) == 2 and v["pins"][0].endswith("dolphin.desktop")'
[[ $(js "panels().forEach(function(p){ print(p.widgets('org.kde.plasma.icontasks').length + p.widgets('org.devium.growing').length); })") == 0 ]]; say $? "and nothing of the old one is left"
for s in $(seq 2 9); do devium-dock "$s" >/dev/null || say 1 "style $s"; sleep 3; to 0; sleep 1; pic "20-style-$s"; is "style $s grows" 'v["lifted"]' .1; away; done
devium-dock 0; sleep 3; [[ $(js "panels().forEach(function(p){ print(p.widgets('org.kde.plasma.icontasks').length + ' '); })") == *1* ]]; say $? "KDE's own panel has KDE's own list again"
fi
errors=$(grep -a "org.devium.dock" /tmp/plasma.log | grep -v 'NOW\|XF86' | sort | uniq -c); [[ -z $errors ]]; say $? "errors: ${errors:-none}"
grep -a "devium-dock-hide" /tmp/kwin.log | sort | uniq -c | head
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "NOT GOOD"
if [[ -n ${PICTURES:-} ]]; then      # in the log, as text: small copies of the pictures
    python3 -c 'import base64, glob, os, sys
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PyQt6.QtGui import QImage
for f in sorted(glob.glob("/tmp/shots/*.png")):
    b = QByteArray(); io = QBuffer(b); io.open(QIODevice.OpenModeFlag.WriteOnly)
    QImage(f).scaledToWidth(1100, Qt.TransformationMode.SmoothTransformation).save(io, "JPG", 75)
    print("@@", os.path.basename(f)[:-4]); print(base64.b64encode(bytes(b)).decode())'
fi
exit $bad
