// One thing on the boot screen in the editor: the same pictures and movements as the real one (usr/lib/devium/boot_screen.py).
import QtQuick

Item {
    id: v
    property var item: ({})          // with files: [picture, ...], and w and h: how big the first is on a screen of 1080 lines
    property real u: 1
    property real load: 0.4
    property bool move: true
    readonly property string kind: item.type || ""
    readonly property string motion: move ? item.motion || "still" : "still"
    readonly property var files: item.files || []
    property real t: 0
    width: (kind === "dots" ? (item.w || 0) * (1 + 1.7 * (files.length - 1)) : kind === "percent" ? (item.w || 0) * 3.4 : item.w || 0) * u
    height: (item.h || 0) * u
    opacity: (item.opacity || 100) / 100 * (motion === "breathe" ? 0.65 + 0.35 * Math.sin(t / 25) : motion === "blink" ? 0.5 + 0.5 * Math.sin(t / 10)
             : motion === "fade" ? Math.min(1, t % 300 / 60) : 1)
    readonly property real late: Math.pow(1 - Math.min(1, t % 300 / 45), 2)      // things that come in do it again and again here
    transform: Translate {
        x: v.motion === "sway" ? 18 * v.u * Math.sin(v.t / 30) : v.motion === "in" ? -1920 * v.u * v.late : 0
        y: v.motion === "float" ? 12 * v.u * Math.sin(v.t / 30) : v.motion === "bounce" ? -34 * v.u * Math.abs(Math.sin(v.t / 16)) : v.motion === "up" ? 540 * v.u * v.late : 0
    }
    Timer { interval: 40; repeat: true; running: v.move && v.visible; onTriggered: v.t += 2 }      // plymouth counts 50 a second
    component Art: Image { smooth: true; mipmap: true; cache: false }
    Repeater {
        model: v.kind === "dots" ? v.files.length : 0
        Art {
            required property int index
            source: v.files[index] || ""
            width: (v.item.w || 0) * v.u; height: (v.item.h || 0) * v.u
            x: index * width * 1.7
            opacity: 0.3 + 0.7 * Math.abs(Math.sin(v.t / 12 - index * 0.6))
        }
    }
    Art { visible: v.kind === "bar"; source: visible ? v.files[0] || "" : ""; anchors.fill: parent }
    Item {
        visible: v.kind === "bar"
        width: Math.max(parent.height, parent.width * v.load); height: parent.height; clip: true
        x: v.item.from === "right" ? parent.width - width : v.item.from === "middle" ? (parent.width - width) / 2 : 0
        Art { source: v.kind === "bar" ? v.files[1] || "" : ""; width: v.width; height: v.height; x: -parent.x }
    }
    Row {      // how far it is, in percent
        visible: v.kind === "percent"
        anchors.centerIn: parent
        Repeater { model: visible ? [...String(Math.round(v.load * 100)).split("").map(Number), 10] : []
            Art { required property int modelData; source: v.kind === "percent" ? v.files[modelData] || "" : ""; height: v.height; width: implicitHeight ? height * implicitWidth / implicitHeight : 0 } }
    }
    Row {      // as if you were typing a password
        visible: v.kind === "password"
        anchors.centerIn: parent
        spacing: (v.item.dot || 0) * 0.6 * v.u
        Repeater { model: 6; Art { source: v.kind === "password" ? v.files[1] || "" : ""; width: (v.item.dot || 0) * v.u; height: width } }
    }
    Art {
        visible: v.kind !== "bar" && v.kind !== "dots" && v.kind !== "percent"
        anchors.fill: parent
        source: visible && v.files.length ? v.files[v.kind === "password" ? 0 : Math.floor(v.t / 4) % v.files.length] : ""
        rotation: v.kind === "ring" ? v.t / 9 * 57.3 : v.motion === "spin" ? v.t / 30 * 57.3 : 0
    }
}
