// One thing on your own lock screen: a clock, some text, a picture, a widget... `item` says what it looks like
// (usr/lib/devium/lock_screen.py), u is how many pixels one is (1 on a screen that is 1080 high).
import QtQuick
import QtQuick.Effects

Item {
    id: v
    property var item: ({})
    property var feeds: ({})          // {name, battery, music, weather, folder}
    property real u: 1
    property bool move: true          // false: hold still
    readonly property real k: u * (item.size || 100) / 100
    readonly property string kind: item.type || ""
    readonly property bool card: ["music", "calendar"].indexOf(kind) >= 0 || item.look === "card"
    property date now: new Date()
    implicitWidth: what.item ? what.item.implicitWidth * (card ? k : 1) : 0
    implicitHeight: what.item ? what.item.implicitHeight * (card ? k : 1) : 0
    width: implicitWidth
    height: implicitHeight
    opacity: (item.opacity || 100) / 100 * shine
    property real shine: 1
    property real rise: 0
    transform: Translate { y: v.rise * v.u }
    SequentialAnimation on shine {
        running: v.move && v.item.motion === "breathe"; loops: Animation.Infinite
        onRunningChanged: if (!running) v.shine = 1
        NumberAnimation { to: 0.45; duration: 2200; easing.type: Easing.InOutSine }
        NumberAnimation { to: 1; duration: 2200; easing.type: Easing.InOutSine }
    }
    SequentialAnimation on rise {
        running: v.move && v.item.motion === "float"; loops: Animation.Infinite
        onRunningChanged: if (!running) v.rise = 0
        NumberAnimation { to: 12; duration: 2400; easing.type: Easing.InOutSine }
        NumberAnimation { to: -12; duration: 2400; easing.type: Easing.InOutSine }
    }
    Timer { interval: v.item.seconds ? 1000 : 5000; repeat: true; running: v.visible && ["clock", "date", "greeting"].indexOf(v.kind) >= 0; triggeredOnStart: true; onTriggered: v.now = new Date() }

    component Words: Text {
        color: v.item.colour || "#ffffff"
        font.family: v.item.font || Theme.font
        font.weight: v.item.bold === false ? Font.Normal : Font.Bold
        textFormat: Text.PlainText
        style: v.item.shadow === false ? Text.Normal : Text.Raised
        styleColor: "#50000000"
    }
    Loader {
        id: what
        sourceComponent: v.kind === "clock" ? (v.item.face === "hands" ? hands : v.item.face === "stacked" ? stacked : digits)
                       : v.kind === "date" ? day : v.kind === "greeting" ? hello : v.kind === "text" ? words : v.kind === "picture" ? picture : v.kind === "box" ? box
                       : v.kind === "music" ? music : v.kind === "calendar" ? calendar : v.kind === "weather" ? (v.card ? weather : weatherLine)
                       : v.kind === "battery" ? (v.card ? battery : batteryLine) : null
        scale: v.card ? v.k : 1
        transformOrigin: Item.TopLeft
    }
    function hour() { return v.item.twelve ? String(now.getHours() % 12 || 12) : Qt.formatTime(now, "HH") }

    Component {
        id: digits
        Words {
            text: v.hour() + Qt.formatTime(v.now, v.item.seconds ? ":mm:ss" : ":mm")
            font.pixelSize: Math.max(6, 150 * v.k)
            font.weight: v.item.face === "thin" ? Font.Light : v.item.bold === false ? Font.Normal : Font.Bold
            font.features: { "tnum": 1 }
        }
    }
    Component {
        id: stacked
        Words {
            text: (v.item.twelve ? v.hour() : Qt.formatTime(v.now, "HH")) + "\n" + Qt.formatTime(v.now, "mm")
            font.pixelSize: Math.max(6, 170 * v.k)
            lineHeight: 0.82
            horizontalAlignment: Text.AlignHCenter
        }
    }
    Component {
        id: hands
        Item {
            implicitWidth: 260 * v.k; implicitHeight: 260 * v.k
            readonly property color ink: v.item.colour || "#ffffff"
            Repeater {
                model: 12
                Item {
                    required property int index
                    anchors.fill: parent; rotation: index * 30
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: (parent.index % 3 ? 3 : 6) * v.k; height: (parent.index % 3 ? 10 : 18) * v.k; radius: width / 2
                        color: v.item.colour || "#ffffff"; opacity: parent.index % 3 ? 0.55 : 1
                    }
                }
            }
            component Hand: Item {
                property real length: 0.3
                property real wide: 8
                property color ink: "#ffffff"
                anchors.fill: parent
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: parent.height / 2 - height + width / 2
                    width: parent.wide * v.k; height: parent.height * parent.length; radius: width / 2; color: parent.ink
                }
            }
            Hand { length: 0.27; wide: 11; ink: parent.ink; rotation: (v.now.getHours() % 12 + v.now.getMinutes() / 60) * 30 }
            Hand { length: 0.41; wide: 7; ink: parent.ink; rotation: v.now.getMinutes() * 6 }
            Hand { visible: !!v.item.seconds; length: 0.44; wide: 3; ink: Theme.accent; rotation: v.now.getSeconds() * 6 }
            Rectangle { anchors.centerIn: parent; width: 16 * v.k; height: width; radius: width / 2; color: Theme.accent }
        }
    }
    Component { id: day; Words { text: Qt.formatDate(v.now, v.item.short ? "ddd d MMM" : "dddd d MMMM"); font.pixelSize: Math.max(6, 34 * v.k) } }
    Component {
        id: hello
        Words {
            readonly property int h: v.now.getHours()
            text: (h < 5 ? "Good night" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening") + (v.item.name !== false && v.feeds.name ? ", " + v.feeds.name : "")
            font.pixelSize: Math.max(6, 40 * v.k)
        }
    }
    Component { id: words; Words { text: v.item.text || " "; font.pixelSize: Math.max(6, 40 * v.k) } }
    Component {
        id: picture
        Item {
            readonly property real shape: art.implicitHeight > 0 ? art.implicitWidth / art.implicitHeight : 1
            implicitHeight: Math.min(240 * v.k, 427 * v.k / shape)
            implicitWidth: implicitHeight * shape
            AnimatedImage {
                id: art
                anchors.fill: parent
                source: v.item.picture ? "file://" + (v.feeds.folder || "") + "/" + v.item.picture : ""
                playing: v.move
                smooth: true; mipmap: true
                visible: !v.item.round
            }
            Rectangle { id: shape; anchors.fill: parent; radius: Math.min(width, height) * (v.item.round || 0) / 100; visible: false; layer.enabled: true }
            MultiEffect { anchors.fill: parent; source: art; visible: !!v.item.round; maskEnabled: true; maskSource: shape; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
        }
    }
    Component {
        id: box
        Rectangle {
            implicitWidth: (v.item.width || 100) * v.u; implicitHeight: (v.item.height || 100) * v.u
            radius: Math.min((v.item.round || 0) * v.u, width / 2, height / 2)
            opacity: 1 - (v.item.see || 0) / 100
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: v.item.colour || "#10141a" }
                GradientStop { position: 1; color: v.item.colour2 || "#10141a" }
            }
        }
    }
    Component { id: weather; WeatherView { width: implicitWidth; height: implicitHeight; info: v.feeds.weather || ({ ok: false, error: "The weather comes in a moment" }) } }
    Component { id: weatherLine; Words { readonly property var w: v.feeds.weather || ({}); text: w.ok ? w.icon + " " + w.temp + "  " + w.text : " "; font.pixelSize: Math.max(6, 30 * v.k) } }
    Component { id: battery; BatteryView { width: implicitWidth; height: implicitHeight; info: v.feeds.battery || ({}) } }
    Component {
        id: batteryLine
        Words {
            readonly property var b: v.feeds.battery || ({})
            text: b.battery === undefined || b.battery === null ? " " : (b.charging ? "⚡ " : "🔋 ") + b.battery + "%"
            font.pixelSize: Math.max(6, 26 * v.k)
        }
    }
    Component { id: music; NowPlayingView { width: implicitWidth; height: implicitHeight; info: v.feeds.music || ({}) } }
    Component { id: calendar; CalendarView { width: implicitWidth; height: implicitHeight; today: v.now } }
}
