// The screen you design on (lock screen, boot screen and boot menu, tools_design.py). Drag things, pull their corners, turn them,
// pick several with Shift or by drawing a box around them. Things snap to each other and to the middle (hold Alt to stop that).
import QtQuick
import org.devium.widgets

Rectangle {
    id: stage
    property string kind: "lock"
    property var back: ({})
    property string picture: ""
    property var items: []
    property var feeds: ({})
    property color accent: "#8fb4d8"
    property real shape: 16 / 9
    property var chosen: []          // the numbers of what is picked
    property bool playing: true
    property real load: 0            // how full the bars are, in the picture
    property real zoom: 1
    property real panX: 0
    property real panY: 0
    property bool snapping: true
    signal picked(string numbers)            // JSON: [2, 3]
    signal changed(string what)              // JSON: [{n: 2, x: 0.5, ...}, ...]
    signal command(string name)
    color: "transparent"
    clip: true
    focus: true
    Binding { target: Theme; property: "accent"; value: stage.accent }
    NumberAnimation on load { from: 0.02; to: 1; duration: 6000; loops: Animation.Infinite; running: stage.kind !== "lock" && stage.playing }

    function sizeOf(n) { const i = things.itemAt(n); return i ? [i.width / screen.width, i.height / screen.height] : [0, 0] }
    function choose(list) { picked(JSON.stringify(list)) }
    function nudge(x, y) { changed(JSON.stringify(chosen.filter(n => items[n] && !items[n].fixed).map(n => ({n: n, x: items[n].x + x, y: items[n].y + y})))) }
    Keys.onPressed: e => {
        const by = e.modifiers & Qt.ShiftModifier ? 0.02 : 0.002, ctrl = e.modifiers & Qt.ControlModifier, up = e.modifiers & Qt.ShiftModifier
        const x = e.key === Qt.Key_Left ? -by : e.key === Qt.Key_Right ? by : 0, y = e.key === Qt.Key_Up ? -by : e.key === Qt.Key_Down ? by : 0
        const keys = {[Qt.Key_C]: "copy", [Qt.Key_X]: "cut", [Qt.Key_V]: "paste", [Qt.Key_D]: "twice", [Qt.Key_A]: "all", [Qt.Key_Z]: up ? "redo" : "undo", [Qt.Key_Y]: "redo",
                      [Qt.Key_BracketRight]: "front", [Qt.Key_BracketLeft]: "behind", [Qt.Key_0]: "fit", [Qt.Key_Plus]: "bigger", [Qt.Key_Equal]: "bigger", [Qt.Key_Minus]: "smaller"}
        if ((x || y) && chosen.length) nudge(x, y)
        else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) command("remove")
        else if (e.key === Qt.Key_Escape && chosen.length) choose([])
        else if (e.key === Qt.Key_Tab && items.length) choose([((chosen.length ? chosen[0] : -1) + 1) % items.length])
        else if (ctrl && keys[e.key]) command(keys[e.key])
        else return
        e.accepted = true
    }
    WheelHandler {
        acceptedModifiers: Qt.ControlModifier
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: e => stage.setZoom(stage.zoom * Math.pow(1.0015, e.angleDelta.y))
    }
    PinchHandler { target: null; onScaleChanged: d => stage.setZoom(stage.zoom * d) }
    function setZoom(z) {
        zoom = Math.max(0.4, Math.min(6, z))
        if (zoom <= 1) { panX = 0; panY = 0 }
    }

    Item {
        id: screen
        readonly property real room: 26          // the handles need some
        readonly property real fits: Math.min(parent.width - room, (parent.height - room) * stage.shape)
        width: Math.max(20, fits * stage.zoom)
        height: width / stage.shape
        x: (parent.width - width) / 2 + stage.panX
        y: (parent.height - height) / 2 + stage.panY
        readonly property real u: Math.min(width / 1920, height / 1080)
        Item {
            id: glass      // what is really on the screen
            anchors.fill: parent
            clip: true
            LockBack { anchors.fill: parent; back: stage.back; picture: stage.picture }
            Repeater { id: things; model: stage.items.length; Thing {} }
        }
        MouseArea {      // the empty part: draw a box around things, or move the view with the middle button
            id: empty
            z: -1
            anchors { fill: parent; margins: -2000 }
            acceptedButtons: Qt.LeftButton | Qt.MiddleButton
            property point from
            property point at
            property bool boxes: false
            onPressed: e => { stage.forceActiveFocus(); from = Qt.point(e.x, e.y); at = from; if (e.button === Qt.LeftButton && !(e.modifiers & Qt.ShiftModifier)) stage.choose([]) }
            onPositionChanged: e => {
                if (pressedButtons & Qt.MiddleButton) { stage.panX += e.x - from.x; stage.panY += e.y - from.y; return }
                at = Qt.point(e.x, e.y)
                boxes = boxes || Math.hypot(at.x - from.x, at.y - from.y) > 5
            }
            onReleased: {
                if (boxes) {
                    const l = Math.min(from.x, at.x) - 2000, r = Math.max(from.x, at.x) - 2000, t = Math.min(from.y, at.y) - 2000, b = Math.max(from.y, at.y) - 2000, list = []
                    for (let n = 0; n < things.count; n++) { const i = things.itemAt(n); if (i && i.x < r && i.x + i.width > l && i.y < b && i.y + i.height > t) list.push(n) }
                    stage.choose(list)
                }
                boxes = false
            }
        }
        Rectangle {
            visible: empty.boxes
            x: Math.min(empty.from.x, empty.at.x) - 2000; y: Math.min(empty.from.y, empty.at.y) - 2000
            width: Math.abs(empty.at.x - empty.from.x); height: Math.abs(empty.at.y - empty.from.y)
            color: Qt.alpha(stage.accent, 0.15); border { width: 1; color: stage.accent }
        }
        Rectangle { visible: hand.guideX >= 0; x: hand.guideX * parent.width; width: 1; height: parent.height; color: "#ff4fa3" }
        Rectangle { visible: hand.guideY >= 0; y: hand.guideY * parent.height; height: 1; width: parent.width; color: "#ff4fa3" }

        // -------------------------------------------------------- the frame around what is picked
        Repeater {
            model: stage.chosen.length
            Rectangle {
                required property int index
                readonly property var it: things.count, things.itemAt(stage.chosen[index])
                visible: !!it
                x: it ? it.x - 1 : 0; y: it ? it.y - 1 : 0; width: it ? it.width + 2 : 0; height: it ? it.height + 2 : 0
                rotation: it ? it.rotation : 0
                color: "transparent"; border { width: 2; color: it && it.item.fixed ? "#e0a050" : stage.accent }
            }
        }
        Item {      // corners and edges to pull, and the round one to turn it
            id: frame
            readonly property var it: things.count && stage.chosen.length === 1 ? things.itemAt(stage.chosen[0]) : null
            readonly property bool free: !!it && !it.item.fixed
            readonly property bool two: free && it.item.width !== undefined      // its width and height can differ
            visible: free
            x: it ? it.x : 0; y: it ? it.y : 0; width: it ? it.width : 0; height: it ? it.height : 0
            rotation: it ? it.rotation : 0
            Repeater {
                model: [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1], [-1, 0], [1, 0]]
                Rectangle {
                    id: knob
                    required property var modelData
                    readonly property int hx: modelData[0]
                    readonly property int hy: modelData[1]
                    readonly property bool corner: hx !== 0 && hy !== 0
                    visible: corner ? !!frame.it && (frame.it.item.size !== undefined || frame.two) : frame.two && (hx ? frame.height : frame.width) > 26
                    width: corner ? 12 : hx ? 7 : 20; height: corner ? 12 : hx ? 20 : 7; radius: 6
                    x: (hx + 1) / 2 * frame.width - width / 2; y: (hy + 1) / 2 * frame.height - height / 2
                    color: "#ffffff"; border { width: 1; color: stage.accent }
                    MouseArea {
                        anchors { fill: parent; margins: -5 }
                        cursorShape: knob.corner ? (knob.hx === knob.hy ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor) : knob.hx ? Qt.SizeHorCursor : Qt.SizeVerCursor
                        preventStealing: true
                        property var was: null
                        onPressed: { stage.forceActiveFocus(); const t = frame.it; was = {t: t, w: t.width, h: t.height, x: t.x + t.width / 2, y: t.y + t.height / 2, a: t.rotation * Math.PI / 180} }
                        onPositionChanged: e => {
                            if (!was || !was.t) return
                            const p = mapToItem(screen, e.x, e.y), dx = p.x - was.x, dy = p.y - was.y, c = Math.cos(was.a), s = Math.sin(was.a)
                            const lx = dx * c + dy * s, ly = dy * c - dx * s, middle = e.modifiers & Qt.ControlModifier      // from the middle: both sides
                            let w = knob.hx ? Math.max(6, middle ? Math.abs(lx) * 2 : lx * knob.hx + was.w / 2) : was.w, h = knob.hy ? Math.max(4, middle ? Math.abs(ly) * 2 : ly * knob.hy + was.h / 2) : was.h
                            if (knob.corner && (!frame.two || e.modifiers & Qt.ShiftModifier)) { const f = Math.max(w / was.w, h / was.h); w = was.w * f; h = was.h * f }
                            const mx = middle ? 0 : (w - was.w) / 2 * knob.hx, my = middle ? 0 : (h - was.h) / 2 * knob.hy
                            was.t.live = {fx: w / was.w, fy: h / was.h, x: (was.x + mx * c - my * s) / screen.width, y: (was.y + mx * s + my * c) / screen.height}
                        }
                        onReleased: {
                            const t = was && was.t, l = t && t.live
                            was = null
                            if (!l) return
                            const i = t.item, out = {n: t.index, x: l.x, y: l.y}
                            if (i.width !== undefined) { out.width = i.width * l.fx; out[i.height !== undefined ? "height" : "thick"] = (i.height !== undefined ? i.height : i.thick) * l.fy }
                            else out.size = i.size * l.fx
                            stage.changed(JSON.stringify([out]))
                            t.live = null
                        }
                        onCanceled: { if (was && was.t) was.t.live = null; was = null }
                    }
                }
            }
            Rectangle {
                visible: !!frame.it && frame.it.turns
                x: (frame.width - width) / 2; y: frame.it && frame.it.y < 40 ? frame.height + 16 : -34
                width: 20; height: 20; radius: 10; color: "#ffffff"; border { width: 1; color: stage.accent }
                Text { anchors.centerIn: parent; text: "⟳"; font.pixelSize: 13; color: "#30343c" }
                MouseArea {
                    anchors { fill: parent; margins: -5 }
                    cursorShape: Qt.PointingHandCursor
                    preventStealing: true
                    onPositionChanged: e => {
                        const t = frame.it, p = mapToItem(screen, e.x, e.y)
                        if (!t) return
                        let a = Math.atan2(p.y - t.y - t.height / 2, p.x - t.x - t.width / 2) * 180 / Math.PI + (t.y < 40 ? -90 : 90)
                        a = ((a + 540) % 360) - 180
                        if (!(e.modifiers & Qt.AltModifier) && Math.abs(a - Math.round(a / 15) * 15) < 3) a = Math.round(a / 15) * 15
                        t.angle = a
                    }
                    onReleased: { const t = frame.it; if (t && t.angle !== null) { const a = t.angle; stage.changed(JSON.stringify([{n: t.index, turn: a}])); t.angle = null } }
                    onCanceled: if (frame.it) frame.it.angle = null
                }
            }
        }
        Rectangle {      // says how big or how far turned it is, while you pull
            readonly property var it: frame.it
            visible: !!it && (it.live !== null || it.angle !== null)
            x: it ? it.x + it.width / 2 - width / 2 : 0; y: it ? it.y + it.height + 12 : 0
            width: tells.implicitWidth + 14; height: 20; radius: 10; color: "#e0202329"
            Text { id: tells; anchors.centerIn: parent; color: "#ffffff"; font.pixelSize: 11
                   text: !parent.it ? "" : parent.it.angle !== null ? Math.round(parent.it.angle) + "°" : Math.round(parent.it.width / screen.u) + " × " + Math.round(parent.it.height / screen.u) }
        }
    }

    QtObject {      // moving things
        id: hand
        property bool held: false
        property real byX: 0
        property real byY: 0
        property real guideX: -1
        property real guideY: -1
        function stops(up) {      // where others begin, are in the middle, and end
            const all = [0, 0.5, 1]
            for (let n = 0; n < things.count; n++) {
                const i = things.itemAt(n)
                if (!i || stage.chosen.indexOf(n) >= 0) continue
                const a = up ? i.y / screen.height : i.x / screen.width, s = up ? i.height / screen.height : i.width / screen.width
                all.push(a, a + s / 2, a + s)
            }
            return all
        }
        function snap(v, half, list, near) {      // v: the middle. The closest stop for its start, middle or end: [middle, where the line is]
            let best = [v, -1], far = near
            for (const s of list) for (const part of [0, -half, half]) { const d = Math.abs(v + part - s); if (d < far) { far = d; best = [s - part, s] } }
            return best
        }
    }

    component Thing: Item {
        id: one
        required property int index
        readonly property var item: stage.items[index] || ({})
        readonly property bool mine: stage.chosen.indexOf(index) >= 0
        readonly property bool turns: item.turn !== undefined && item.turns !== false
        property var live: null          // while a corner is pulled: {fx, fy, x, y}
        property var angle: null         // while it is turned
        readonly property bool moving: hand.held && mine && !item.fixed
        readonly property real wide: Math.max(4, what.item ? what.item.width : 0)
        readonly property real high: Math.max(4, what.item ? what.item.height : 0)
        width: wide * (live ? live.fx : 1)
        height: high * (live ? live.fy : 1)
        x: screen.width * (live ? live.x : (item.x || 0) + (moving ? hand.byX : 0)) - width / 2
        y: screen.height * (live ? live.y : (item.y || 0) + (moving ? hand.byY : 0)) - height / 2
        z: stage.kind === "lock" ? item.type === "password" : stage.kind === "grub" && ["menu", "count", "bar"].indexOf(item.type) >= 0      // these are always on top in the end
        rotation: angle !== null ? angle : turns ? item.turn : 0
        Loader {
            id: what
            sourceComponent: stage.kind !== "lock" ? boot : one.item.type === "password" ? pass : lock
            transform: Scale { xScale: one.live ? one.live.fx : 1; yScale: one.live ? one.live.fy : 1 }
        }
        Component { id: lock; LockItem { item: one.item; feeds: stage.feeds; u: screen.u; move: stage.playing } }
        Component { id: boot; BootItem { item: one.item; u: screen.u; load: stage.load; move: stage.playing } }
        Component { id: pass; PassItem { item: one.item; feeds: stage.feeds; u: screen.u } }
        Rectangle { anchors { fill: parent; margins: -2 } visible: mouse.containsMouse && !one.mine; color: "transparent"; border { width: 1; color: "#b0ffffff" } }
        MouseArea {      // small things are easier to grab with some room around them
            id: mouse
            property point from
            property bool fresh: false
            anchors { fill: parent; margins: -Math.max(0, (22 - Math.min(one.width, one.height)) / 2) }
            hoverEnabled: true
            cursorShape: one.item.fixed ? Qt.ArrowCursor : hand.held ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            preventStealing: true
            onPressed: e => {
                stage.forceActiveFocus()
                const p = mapToItem(screen, e.x, e.y)
                from = Qt.point(p.x, p.y)
                fresh = false
                if (e.modifiers & Qt.ShiftModifier) stage.choose(one.mine ? stage.chosen.filter(n => n !== one.index) : [...stage.chosen, one.index])
                else if (!one.mine) { stage.choose([one.index]); fresh = true }
            }
            onPositionChanged: e => {
                if (!pressed || one.item.fixed || !one.mine) return
                const p = mapToItem(screen, e.x, e.y)
                if (!hand.held && Math.hypot(p.x - from.x, p.y - from.y) < 3) return
                let x = one.item.x + (p.x - from.x) / screen.width, y = one.item.y + (p.y - from.y) / screen.height
                if (e.modifiers & Qt.ShiftModifier) { if (Math.abs(p.x - from.x) > Math.abs(p.y - from.y)) y = one.item.y; else x = one.item.x }
                hand.guideX = hand.guideY = -1
                if (stage.snapping && !(e.modifiers & Qt.AltModifier)) {
                    const flat = one.rotation % 180 === 0
                    const a = hand.snap(x, flat ? one.width / 2 / screen.width : 0, hand.stops(false), 6 / screen.width), b = hand.snap(y, flat ? one.height / 2 / screen.height : 0, hand.stops(true), 6 / screen.height)
                    x = a[0]; hand.guideX = a[1]; y = b[0]; hand.guideY = b[1]
                }
                hand.byX = x - one.item.x; hand.byY = y - one.item.y
                hand.held = true
            }
            onReleased: e => {
                if (hand.held) {
                    const x = hand.byX, y = hand.byY
                    stage.changed(JSON.stringify(stage.chosen.filter(n => stage.items[n] && !stage.items[n].fixed).map(n => ({n: n, x: stage.items[n].x + x, y: stage.items[n].y + y}))))
                    hand.held = false; hand.byX = hand.byY = 0; hand.guideX = hand.guideY = -1
                } else if (!fresh && !(e.modifiers & Qt.ShiftModifier) && stage.chosen.length > 1) stage.choose([one.index])
            }
            onCanceled: { hand.held = false; hand.byX = hand.byY = 0; hand.guideX = hand.guideY = -1 }
            onDoubleClicked: stage.command("edit")
        }
    }
}
