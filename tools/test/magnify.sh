#!/bin/bash
# Growing icons on real KDE (KWin on a screen that isn't there, in a container): on KDE's own panel, does
# the icon under the mouse grow in a window over the panel, does it all go back, also while the panel is edited, does the panel
# keep its height, and are there no errors? Pictures need a graphics card, so KWin and the widget say where everything is.
source /repo/tools/test/kde-screen.sh
# the widget as it is, plus a line in the log that says what it does
mkdir -p ~/say/plasma/plasmoids; cp -rL /usr/share/plasma/plasmoids/org.devium.growing ~/say/plasma/plasmoids/
sed -i 's/^    Component { id: hider; Scale {} }/&\n    Timer { interval: 250; running: true; repeat: true; onTriggered: { if (root.row \&\& ++root.told === 10) root.tell(root.row, 0); console.warn("NOW", JSON.stringify({works: root.works, shown: big.shown, hidden: root.icons.filter(i => i.hide.xScale === 0).length, first: root.icons.length > 1 ? root.icons[1].icon.mapToGlobal(root.icons[1].icon.width \/ 2, root.icons[1].icon.height \/ 2) : null, name: root.nameOf(root.under), grown: root.icons.map(i => Math.round(i.copy.now) + "\/" + Math.round(i.copy.size)), panel: root.panel ? [root.panel.width, root.panel.height] : null})) } }\n    property int told: 0\n    function tell(i, d) { console.warn("TREE", " ".repeat(d) + i.toString().replace(\/\\(0x.*\/, "") + " " + Math.round(i.width) + "x" + Math.round(i.height) + (i.visible ? "" : " hidden") + (i.source !== undefined ? " source " + i.source : "")); if (d < 14) for (const c of i.children) tell(c, d + 1) }/' ~/say/plasma/plasmoids/org.devium.growing/contents/ui/main.qml
now() { grep -a "NOW" /tmp/plasma.log | tail -1 | sed 's/.*NOW //'; }
part() { python3 -c 'import json, sys; v = json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$(now)" "$1"; }
try() {      # NAME: point at the first app on the panel at the bottom
    mouse 800 200 802 200; sleep 1.2
    say "$(part 'int(not (v["works"] and not v["shown"] and v["hidden"] == 0))')" "$1, at rest: $(now)"
    local x y; read -r x y < <(part 'str(round(v["first"]["x"])) + " " + str(round(v["first"]["y"]))')
    mouse $((x + 8)) "$y" "$x" "$y"; sleep 1
    say "$(part 'int(not (v["shown"] and v["hidden"] > 0 and any(int(g.split("/")[0]) > 1.25 * int(g.split("/")[1]) > 0 for g in v["grown"])))')" "$1, mouse on the first app: $(now)"
    where > /tmp/where; cat /tmp/where
    python3 - <<'P'
rows = [line.split() for line in open("/tmp/where")]
panels = [[int(n) for n in r[1:]] for r in rows if r[0] == "panel"]      # the window with the icons counts as one too
good = any(o[1] + o[3] == p[1] + p[3] and o[3] == p[3] + 72 and o[0] == 0 and o[2] == 1600 for o in panels for p in panels)
raise SystemExit(not good)
P
    say $? "$1: KWin put the window with the icons right over the panel"
    mouse 800 200 802 200; sleep 1.2
    say "$(part 'int(not (not v["shown"] and v["hidden"] == 0))')" "$1, mouse gone: $(now)"
    edit true; mouse $((x + 8)) "$y" "$x" "$y"; sleep 1
    say "$(part 'int(v["works"] or v["shown"] or v["hidden"] > 0)')" "$1, while editing the panel: $(now)"
    edit false; mouse 800 200 802 200
}

kde
js "panels().forEach(function(p){ p.widgets('org.kde.plasma.icontasks').forEach(function(w){ w.currentConfigGroup=['General']; w.writeConfig('launchers',['applications:org.kde.konsole.desktop','applications:org.kde.dolphin.desktop']); w.reloadConfig(); }); });"
high=$(height)
devium-dock grow on; say $? "devium-dock grow on"; sleep 2
try "KDE's own panel"
[[ -n $high && $(height) == "$high" ]]; say $? "KDE's own panel is as high as before ($high, now $(height))"
devium-dock grow off; sleep 1; [[ $(js "panels().forEach(function(p){ print(p.widgets('org.devium.growing').length); })") == 0 ]]; say $? "off takes it away"
errors=$(grep -a "devium.growing" /tmp/plasma.log | grep -v 'NOW\|TREE' | sort | uniq -c); [[ -z $errors ]]; say $? "errors: ${errors:-none}"
[[ $bad == 0 ]] && echo "ALL GOOD" || { echo "NOT GOOD"; grep -a TREE /tmp/plasma.log | sed "s/.*TREE //" | head -150; js "panels().forEach(function(p){ print(p.location + ' ' + p.height + ' ' + p.widgets().map(function(w){ return w.type; }).join(' ') + ' | '); })"; cat ~/.config/devium/dock.js | head -60; grep -av "NOW\|TREE\|PipeWire\|udisks" /tmp/plasma.log | tail -12; }
exit $bad
