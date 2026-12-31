#!/bin/bash
# The Now playing widget on real KDE, on the desktop (three looks) and in a panel, with a music player that isn't really there.
# Does it show the song, change with it, and do the buttons, the scroll wheel and a click in the song reach the player?
source /repo/tools/test/kde-screen.sh
P=org.devium.nowplaying
mkdir -p ~/say/plasma/plasmoids /tmp/shots; cp -rL /usr/share/plasma/plasmoids/$P ~/say/plasma/plasmoids/
python3 - ~/say/plasma/plasmoids/$P/contents/ui/main.qml <<'E2'
import sys
f = sys.argv[1]; s = open(f).read().rstrip()
open(f, "w").write(s[:-1] + """
    // where every button is, for the test
    function all(i, out) { if (!i) return out; if (i.modelData !== undefined && i.can !== undefined && i.visible && i.width > 0) out[i.modelData] = i.mapToItem(null, i.width / 2, i.height / 2); for (const c of i.children || []) all(c, out); return out }
    Timer { interval: 300; running: true; repeat: true; onTriggered: { try {
        const me = root.inPanel ? root.compactRepresentationItem : root.fullRepresentationItem, p = me ? me.mapToItem(null, 0, 0) : null, w = root.Window.window, b = all(me, {})
        for (const k in b) b[k] = [Math.round(b[k].x), Math.round(b[k].y)]
        console.log("NOW " + (root.inPanel ? "panel " : "desk ") + JSON.stringify({title: root.info.title || "", artist: root.info.artist || "", status: root.info.status || "", now: root.now, length: root.length,
            lyric: root.lyric, look: root.look, open: root.expanded, box: p ? [p.x, p.y, me.width, me.height].map(Math.round) : null, win: w ? [w.width, w.height] : null, buttons: b, state: Plasmoid.status}))
    } catch (e) { console.log("NOW oops " + e) } } }
}
""")
E2
pic() { python3 -B /repo/tools/test/kde_picture.py "/tmp/shots/$1.png" 2>/tmp/pic.log || head -c 600 /tmp/pic.log; }
now() { grep -a "NOW $K" /tmp/plasma.log | tail -1 | sed "s/.*NOW $K //"; }
part() { python3 -c 'import json, sys; v = json.loads(sys.argv[1]); print(eval(sys.argv[2]))' "$(now)" "$1" 2>/dev/null; }
is() { sleep "${3:-1}"; [[ $(part "$2") == True ]]; local r=$?; say $r "$1"; [[ $r == 0 ]] || now; }      # NAME CONDITION [SECONDS]
heard() { sleep .5; tail -1 /tmp/player.log | grep -q "$2"; local r=$?; say $r "$1"; [[ $r == 0 ]] || tail -3 /tmp/player.log; }

spot() {      # EXPRESSION for [x, y] in its window: where that is on the screen
    local x y w h X Y; read -r x y w h < <(part "' '.join(map(str, list($1) + v['win']))"); X=0 Y=0
    [[ $K == desk ]] || read -r X Y < <(where | sed -n "s/^panel //p" | awk -v w="$w" -v h="$h" '($3 - w) ^ 2 < 9 && ($4 - h) ^ 2 < 9 {print int($1), int($2)}')
    [[ $X && $x ]] && echo $((X + x)) $((Y + y)); }
to() { local x y; read -r x y < <(spot "$1"); mouse $((x + 4)) "$y" "$x" "$y"; }
away() { mouse 800 300 802 300; }
panel() { js "panels().forEach(function(p){ p.widgets('$P').forEach(function(w){ w.currentConfigGroup=['General']; $1 w.reloadConfig(); }); });" >/dev/null; sleep 1.5; }
kde
# a player with two songs; it writes down what it is asked
python3 - <<'E2'
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter, QLinearGradient
import os; os.environ["QT_QPA_PLATFORM"] = "offscreen"
a = QGuiApplication([])
for n, c, d in ((1, "#e8a13c", "#7a2f8f"), (2, "#2fa6a0", "#1b2f6b")):
    i = QImage(640, 640, QImage.Format.Format_RGB32); p = QPainter(i); g = QLinearGradient(0, 0, 640, 640); g.setColorAt(0, QColor(c)); g.setColorAt(1, QColor(d)); p.fillRect(i.rect(), g)
    p.setBrush(QColor("#ffffff")); p.setOpacity(.35); p.drawEllipse(180, 120, 280, 280); p.end(); i.save(f"/tmp/cover{n}.png")
E2
cat > /tmp/player.py <<'E2'
import os, sys, time
from gi.repository import Gio, GLib
S = [("Harbour Lights", "The Night Ferry", "Low Tide", "/tmp/cover1.png", 200), ("A very long song name that will never fit in a small panel <b>at all</b>", "Somebody & Friends", "Second", "/tmp/cover2.png", 240)]
now, status, pos, stamp, vol = 0, "Playing", 60.0, time.time(), 0.5
log = lambda *a: print(*a, flush=True)
X = """<node><interface name="org.mpris.MediaPlayer2"><method name="Raise"/><method name="Quit"/><property name="CanQuit" type="b" access="read"/><property name="CanRaise" type="b" access="read"/>
<property name="HasTrackList" type="b" access="read"/><property name="Identity" type="s" access="read"/><property name="DesktopEntry" type="s" access="read"/><property name="SupportedUriSchemes" type="as" access="read"/>
<property name="SupportedMimeTypes" type="as" access="read"/></interface><interface name="org.mpris.MediaPlayer2.Player"><method name="Next"/><method name="Previous"/><method name="Pause"/><method name="PlayPause"/><method name="Stop"/><method name="Play"/>
<method name="Seek"><arg type="x" direction="in"/></method><method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method><signal name="Seeked"><arg type="x"/></signal>
<property name="PlaybackStatus" type="s" access="read"/><property name="Rate" type="d" access="readwrite"/><property name="MinimumRate" type="d" access="read"/><property name="MaximumRate" type="d" access="read"/><property name="Metadata" type="a{sv}" access="read"/><property name="Volume" type="d" access="readwrite"/><property name="Position" type="x" access="read"/>
<property name="CanGoNext" type="b" access="read"/><property name="CanGoPrevious" type="b" access="read"/><property name="CanPlay" type="b" access="read"/><property name="CanPause" type="b" access="read"/><property name="CanSeek" type="b" access="read"/><property name="CanControl" type="b" access="read"/></interface></node>"""
at = lambda: pos + (time.time() - stamp if status == "Playing" else 0)
V = GLib.Variant
def meta():
    t, a, b, c, l = S[now]
    return V("a{sv}", {"mpris:trackid": V("o", f"/t/{now}"), "xesam:title": V("s", t), "xesam:artist": V("as", [a]), "xesam:album": V("s", b), "mpris:artUrl": V("s", "file://" + c), "mpris:length": V("x", l * 1000000)})
def get(_c, _s, _p, _i, n):
    return {"PlaybackStatus": V("s", status), "Metadata": meta(), "Volume": V("d", vol), "Position": V("x", int(at() * 1e6)), "Identity": V("s", "Test player"), "DesktopEntry": V("s", "org.kde.dolphin"), "Rate": V("d", 1), "MinimumRate": V("d", 1), "MaximumRate": V("d", 1),
            "SupportedUriSchemes": V("as", []), "SupportedMimeTypes": V("as", []), "HasTrackList": V("b", False), "CanQuit": V("b", False)}.get(n, V("b", True))
def tell(c, d): c.emit_signal(None, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "PropertiesChanged", V("(sa{sv}as)", ("org.mpris.MediaPlayer2.Player", d, [])))
def call(c, _s, _p, _i, m, args, inv):
    global now, status, pos, stamp
    log(m, *args.unpack()); inv.return_value(None)
    if m in ("Next", "Previous"): now, pos, stamp = 1 - now, 0.0, time.time(); tell(c, {"Metadata": meta()})
    if m in ("PlayPause", "Play", "Pause"): pos = at(); stamp = time.time(); status = "Paused" if status == "Playing" else "Playing"; tell(c, {"PlaybackStatus": V("s", status)})
    if m in ("SetPosition", "Seek"): pos = args.unpack()[-1] / 1e6 + (at() if m == "Seek" else 0); stamp = time.time(); c.emit_signal(None, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", "Seeked", V("(x)", (int(pos * 1e6),)))
def put(c, _s, _p, _i, n, v):
    global vol
    log("set", n, v.unpack()); vol = v.unpack() if n == "Volume" else vol; tell(c, {n: v}); return True
def bus(c, _n):
    for i in Gio.DBusNodeInfo.new_for_xml(X).interfaces: c.register_object("/org/mpris/MediaPlayer2", i, call, get, put)
Gio.bus_own_name(Gio.BusType.SESSION, "org.mpris.MediaPlayer2.test", 0, bus, None, None)
GLib.MainLoop().run()
E2
js "var d = desktops()[0]; var w = d.addWidget('$P', 100, 100, 340, 208);" >/dev/null
[[ ${PART:-} == kde ]] && n=0 || n=1; devium-dock $n >/dev/null; sleep 2; devium-dock music on; say $? "devium-dock music on"; sleep 4; away
K=panel; is "in the panel, nothing on" 'v["title"] == ""'; pic 1-nothing
python3 - <<'E2'
import json, os, sys; sys.path.insert(0, "/usr/lib/devium")
import lyricslib as l; os.makedirs(l.CACHE, exist_ok=True)
json.dump({"synced": [[0, "The boats are coming home"], [50, "Under the harbour lights"], [150, "Good night"]]}, open(l._path({"title": "Harbour Lights", "artist": "The Night Ferry", "album": "Low Tide"}), "w"))
E2
python3 /tmp/player.py > /tmp/player.log 2>&1 & PL=$!
is "the panel shows the song" 'v["title"] == "Harbour Lights" and v["status"] == "Playing" and 55 < v["now"] < 90' 3; pic 2-panel
K=desk; is "the desktop shows it too" 'v["title"] == "Harbour Lights" and v["length"] == 200'; is "with the words being sung" 'v["lyric"] == "Under the harbour lights"' 3; pic 8-words
K=panel
to 'v["buttons"]["playpause"]'; mouse left; heard "pause" PlayPause; is "it says so" 'v["status"] == "Paused"'
mouse left; is "play again" 'v["status"] == "Playing"'
to 'v["buttons"]["next"]'; mouse left; heard "next" Next; is "the next song, from its start" '"never fit" in v["title"] and v["now"] < 8'; away; sleep .5; pic 3-long-name
to '[v["box"][0] + 20, v["box"][1] + v["box"][3] // 2]'; mouse middle; heard "the middle button pauses" PlayPause; mouse middle; sleep .5
mouse wheelup; heard "scroll up: louder" "set Volume 0.55"; mouse wheeldown; heard "scroll down: softer" "set Volume 0.5$"
mouse left; is "a click opens the big one" 'v["open"]' 2; pic 4-open; mouse left; is "and closes it" 'not v["open"]' 1
to 'v["buttons"]["previous"]'; mouse left; heard "previous" Previous
for o in "play true 180" "none true 180" "none false 180" "all true 400"; do read -r b t w <<< "$o"; panel "w.writeConfig('buttons','$b'); w.writeConfig('text',$t); w.writeConfig('widest',$w);"; away; sleep .5; pic "5-panel-$b-$t-$w"; done
devium-dock 2 >/dev/null; sleep 4; [[ $(js "panels().forEach(function(p){ p.widgets('$P').forEach(function(w){ w.currentConfigGroup=['General']; print('=' + w.readConfig('widest') + ';'); }); });") == "=400;" ]]; say $? "another dock style: still there once, as you set it"; pic 6-other-style
panel "w.writeConfig('widest', 180);"
python3 - left <<'E2'
import sys; sys.path.insert(0, "/usr/lib/devium")
import devium_dock as d
d.save_extras(edge=sys.argv[1]); d.apply_extras()
E2
sleep 4; is "on the left" 'v["title"] == "Harbour Lights" and v["box"][3] > v["box"][2]'; pic 7-left
devium-dock music off; sleep 4; [[ $(js "panels().forEach(function(p){ print(p.widgets('$P').length); });") != *1* ]]; say $? "devium-dock music off"
K=desk; pic 8-card
for l in cover:280:280 slim:340:76; do IFS=: read -r l w h <<< "$l"
    js "desktops()[0].widgets('$P').forEach(function(w){ w.remove(); }); var w = desktops()[0].addWidget('$P', 100, 100, $w, $h); w.currentConfigGroup=['General']; w.writeConfig('look','$l'); w.reloadConfig();" >/dev/null
    is "look: $l" "v['look'] == '$l' and v['title'] == 'Harbour Lights'" 3; pic "9-$l"
    to 'v["buttons"]["playpause"]'; mouse left; heard "$l: pause" PlayPause; mouse left; sleep .5
done
read -r x y < <(spot '[v["box"][0] + 190, v["box"][1] + v["box"][3] - 16]'); for d in 0 -3 3 -6 6 -9; do mouse "$x" $((y + d)); mouse left; grep -q SetPosition /tmp/player.log && break; done
heard "a click in the song" SetPosition; is "goes there" '0 < v["now"] < 199'
kill $PL; is "the player is closed" 'v["title"] == ""' 2; pic 10-closed
errors=$(grep -a "$P\|org/devium/widgets" /tmp/plasma.log | grep -v 'NOW ' | sort | uniq -c); echo "errors: ${errors:-none}"; [[ -z $errors ]] || bad=1
[[ $bad == 0 ]] && echo "ALL GOOD" || echo "NOT GOOD"
python3 -c 'import base64, glob, os
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QRect
from PyQt6.QtGui import QImage
for f in sorted(glob.glob("/tmp/shots/*.png")):
    i = QImage(f); n = os.path.basename(f)[:-4]; b = QByteArray(); io = QBuffer(b); io.open(QIODevice.OpenModeFlag.WriteOnly)
    r = QRect(60, 60, 560, 600) if n[:2] in ("8-", "9-", "10") else QRect(0, 100, 420, 700) if "left" in n else QRect(200, i.height() - 420, 1200, 420) if "open" in n else QRect(300, i.height() - 110, 1000, 110)
    i.copy(r).save(io, "JPG", 88); print("@@", n); print(base64.b64encode(bytes(b)).decode())'
exit $bad
