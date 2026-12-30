// The screen you design on (boot screen and lock screen, tools_design.py): drag things, click to pick one, arrow keys to nudge.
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
    property int selected: -1
    property bool playing: true
    property real load: 0            // how full the bars are, in the picture
    signal picked(int n)
    signal moved(int n, real x, real y)
    signal remove()
    color: "transparent"
    focus: true
    Binding { target: Theme; property: "accent"; value: stage.accent }
    NumberAnimation on load { from: 0.02; to: 1; duration: 6000; loops: Animation.Infinite; running: stage.kind === "boot" && stage.playing }
    Keys.onPressed: e => {
        const by = e.modifiers & Qt.ShiftModifier ? 0.02 : 0.002, i = items[selected]
        if (!i) return
        const x = e.key === Qt.Key_Left ? -by : e.key === Qt.Key_Right ? by : 0, y = e.key === Qt.Key_Up ? -by : e.key === Qt.Key_Down ? by : 0
        if (x || y) moved(selected, Math.min(1, Math.max(0, i.x + x)), Math.min(1, Math.max(0, i.y + y)))
        else if (e.key === Qt.Key_Delete || e.key === Qt.Key_Backspace) remove()
        else return
        e.accepted = true
    }

    Item {
        id: screen
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height * stage.shape)
        height: width / stage.shape
        clip: true
        readonly property real u: height / 1080
        LockBack { anchors.fill: parent; back: stage.back; picture: stage.picture }
        MouseArea { anchors.fill: parent; onPressed: { stage.forceActiveFocus(); stage.picked(-1) } }
        Repeater {
            model: stage.items.length
            Item {
                id: one
                required property int index
                readonly property var item: stage.items[index] || ({})
                readonly property bool mine: stage.selected === index
                property real atX: item.x || 0
                property real atY: item.y || 0
                width: Math.max(4, what.item ? what.item.width : 0)
                height: Math.max(4, what.item ? what.item.height : 0)
                x: screen.width * (hand.drag.active ? hand.toX : atX) - width / 2
                y: screen.height * (hand.drag.active ? hand.toY : atY) - height / 2
                Loader { id: what; sourceComponent: stage.kind === "boot" ? boot : lock }
                Component { id: lock; LockItem { item: one.item; feeds: stage.feeds; u: screen.u; move: stage.playing } }
                Component { id: boot; BootItem { item: one.item; u: screen.u; load: stage.load; move: stage.playing } }
                Rectangle {
                    anchors { fill: parent; margins: -4 }
                    visible: one.mine || hand.containsMouse
                    color: "transparent"; radius: 6
                    border { width: one.mine ? 2 : 1; color: one.mine ? stage.accent : "#90ffffff" }
                }
                MouseArea {      // small things are easier to grab with some room around them
                    id: hand
                    property bool held: false
                    property real fromX: 0
                    property real fromY: 0
                    property real toX: 0
                    property real toY: 0
                    readonly property QtObject drag: QtObject { readonly property bool active: hand.held }
                    anchors { fill: parent; margins: -Math.max(0, (22 - Math.min(one.width, one.height)) / 2) }
                    hoverEnabled: true
                    cursorShape: held ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    preventStealing: true
                    onPressed: e => {
                        stage.forceActiveFocus()
                        const p = mapToItem(screen, e.x, e.y)
                        fromX = p.x / screen.width - one.atX; fromY = p.y / screen.height - one.atY
                        toX = one.atX; toY = one.atY
                        stage.picked(one.index)
                    }
                    onPositionChanged: e => {
                        if (!pressed) return
                        const p = mapToItem(screen, e.x, e.y)
                        const snap = (v, near) => Math.abs(v - 0.5) < near && !(e.modifiers & Qt.AltModifier) ? 0.5 : Math.min(1, Math.max(0, v))
                        const x = snap(p.x / screen.width - fromX, 0.012), y = snap(p.y / screen.height - fromY, 0.02)
                        if (!held && Math.abs(x - one.atX) * screen.width < 3 && Math.abs(y - one.atY) * screen.height < 3) return
                        held = true; toX = x; toY = y
                    }
                    onReleased: if (held) { const x = toX, y = toY; held = false; stage.moved(one.index, x, y) }
                    onCanceled: held = false
                }
                Binding { target: guides; property: "x5"; value: hand.toX === 0.5; when: hand.held }
                Binding { target: guides; property: "y5"; value: hand.toY === 0.5; when: hand.held }
            }
        }
        Item {
            id: guides
            property bool x5: false
            property bool y5: false
            anchors.fill: parent
            Rectangle { visible: guides.x5; x: parent.width / 2; width: 1; height: parent.height; color: stage.accent }
            Rectangle { visible: guides.y5; y: parent.height / 2; height: 1; width: parent.width; color: stage.accent }
        }
        Rectangle {      // KDE's password box, so you see what to keep free
            visible: stage.kind === "lock"
            x: (parent.width - width) / 2; y: parent.height * 0.56
            width: 380 * screen.u; height: 46 * screen.u; radius: 8 * screen.u
            color: "#30ffffff"; border { width: 1; color: "#60ffffff" }
            Text { anchors.centerIn: parent; text: "Your password goes here"; color: "#c0ffffff"; font.pixelSize: Math.max(7, 18 * screen.u) }
        }
    }
}
