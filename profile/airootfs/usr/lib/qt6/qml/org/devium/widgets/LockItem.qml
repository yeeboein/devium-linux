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
    property real aside: 0
    property real spun: 0
    transform: [Rotation { origin { x: v.width / 2; y: v.height / 2 } angle: v.spun }, Translate { x: v.aside * v.u; y: v.rise * v.u }]
    SequentialAnimation on aside {
        running: v.move && v.item.motion === "sway"; loops: Animation.Infinite
        onRunningChanged: if (!running) v.aside = 0
        NumberAnimation { to: 18; duration: 2400; easing.type: Easing.InOutSine }
        NumberAnimation { to: -18; duration: 2400; easing.type: Easing.InOutSine }
    }
    NumberAnimation on spun { running: v.move && v.item.motion === "spin"; loops: Animation.Infinite; from: 0; to: 360; duration: 9000; onRunningChanged: if (!running) v.spun = 0 }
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
    Timer { interval: v.item.seconds ? 1000 : 5000; repeat: true; running: v.visible && ["clock", "date", "greeting"].indexOf(v.kind) >= 0 || v.kind === "text" && /[{]/.test(v.item.text || ""); triggeredOnStart: true; onTriggered: v.now = new Date() }

    // the words with an edge and light around them
    component Words: Item {
        id: words
        property string text: ""
        property real size: 40 * v.k
        property int weight: v.item.bold === false ? Font.Normal : Font.Bold
        property bool even: false      // every number as wide
        property real tight: 1
        implicitWidth: ink.implicitWidth
        implicitHeight: ink.implicitHeight
        Repeater {
            model: v.item.edge ? 12 : 0
            One { of: words; required property int index; readonly property real by: v.item.edge / 100 * words.size; x: by * Math.cos(index * Math.PI / 6); y: by * Math.sin(index * Math.PI / 6); color: v.item.edge_colour || "#000000"; style: Text.Normal }
        }
        One { id: ink; of: words; visible: !light.visible }
        Glow { id: light; anchors.fill: ink; source: ink; amount: v.item.glow || 0; colour: v.item.colour || "#ffffff"; u: v.u }
    }
    component One: Letters {
        required property var of
        text: v.item.caps ? of.text.toUpperCase() : of.text
        big: of.size
        font.weight: of.weight
        font.features: of.even ? { "tnum": 1 } : ({})
        lineHeight: of.tight
    }
    component Letters: Text {
        color: v.item.colour || "#ffffff"
        font.italic: !!v.item.italic
        property real big: 20
        font.pixelSize: Math.max(6, big)
        font.letterSpacing: (v.item.space || 0) / 100 * Math.max(6, big)
        horizontalAlignment: v.item.align === "left" ? Text.AlignLeft : v.item.align === "right" ? Text.AlignRight : Text.AlignHCenter
        font.family: v.item.font || Theme.font
        textFormat: Text.PlainText
        style: v.item.shadow === false ? Text.Normal : Text.Raised
        styleColor: "#50000000"
    }
    Loader {
        id: what
        sourceComponent: v.kind === "clock" ? (v.item.face === "hands" ? hands : v.item.face === "stacked" ? stacked : v.item.face === "words" ? spoken : v.item.face === "flip" ? flip : digits)
                       : v.kind === "date" ? day : v.kind === "greeting" ? hello : v.kind === "text" ? words : v.kind === "picture" ? picture : v.kind === "box" ? box : v.kind === "shape" ? shaped : v.kind === "me" ? me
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
            size: 150 * v.k
            weight: v.item.face === "thin" ? Font.Light : v.item.bold === false ? Font.Normal : Font.Bold
            even: true
        }
    }
    Component {
        id: stacked
        Words {
            text: (v.item.twelve ? v.hour() : Qt.formatTime(v.now, "HH")) + "\n" + Qt.formatTime(v.now, "mm")
            size: 170 * v.k
            tight: 0.82
        }
    }
    Component {
        id: spoken      // "ten past four"
        Words {
            readonly property var numbers: ["twelve", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven"]
            readonly property var past: ["", "five", "ten", "a quarter", "twenty", "twenty-five", "half"]
            readonly property int five: Math.round((v.now.getHours() * 60 + v.now.getMinutes()) / 5) % 288
            readonly property int part: five % 12
            readonly property int full: Math.floor(five / 12) + (part > 6 ? 1 : 0)
            text: part === 0 ? numbers[full % 12] + " o'clock" : past[part > 6 ? 12 - part : part] + (part > 6 ? " to " : " past ") + "\n" + numbers[full % 12]
            size: 90 * v.k
        }
    }
    Component {
        id: flip      // every number on a card of its own
        Row {
            spacing: 10 * v.k
            Repeater {
                model: Qt.formatTime(v.now, v.item.twelve ? "hh:mm AP" : v.item.seconds ? "HH:mm:ss" : "HH:mm").replace(/ .*/, "").split("")
                Rectangle {
                    required property string modelData
                    readonly property bool dots: modelData === ":"
                    width: (dots ? 34 : 104) * v.k; height: 160 * v.k; radius: 14 * v.k
                    color: dots ? "transparent" : "#d9161a20"
                    Letters { anchors.centerIn: parent; text: parent.modelData; big: 128 * v.k; font.weight: v.item.bold === false ? Font.Normal : Font.Bold }
                    Rectangle { visible: !parent.dots; anchors.centerIn: parent; width: parent.width; height: Math.max(1, 3 * v.k); color: "#80000000" }
                }
            }
        }
    }
    Component {
        id: shaped
        ShapeView {
            implicitWidth: (v.item.width || 100) * v.u; implicitHeight: (v.item.height || 100) * v.u
            shape: v.item.shape || "square"; colour: v.item.colour || "#8fb4d8"; colour2: v.item.colour2 || colour; way: v.item.way || "across"
            line: (v.item.line || 0) * v.u; round: v.item.round || 0; glow: v.item.glow || 0; u: v.u
        }
    }
    Component {
        id: me      // your own picture, the one you log in with
        Item {
            implicitWidth: 180 * v.k; implicitHeight: 180 * v.k
            Image { id: face; anchors.fill: parent; source: v.feeds.me ? "file://" + v.feeds.me : ""; fillMode: Image.PreserveAspectCrop; sourceSize: Qt.size(512, 512); visible: false; layer.enabled: true }
            Rectangle { id: hole; anchors.fill: parent; radius: Math.min(width, height) * (v.item.round ?? 50) / 100; visible: false; layer.enabled: true }
            Rectangle { anchors.fill: parent; radius: hole.radius; color: Theme.accent; visible: face.status !== Image.Ready
                Letters { anchors.centerIn: parent; text: (v.feeds.name || "?").charAt(0); big: 90 * v.k; font.weight: Font.Bold; color: "#ffffff" } }
            MultiEffect { anchors.fill: parent; source: face; visible: face.status === Image.Ready; maskEnabled: true; maskSource: hole; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
            Rectangle { anchors.fill: parent; radius: hole.radius; color: "transparent"; border { width: (v.item.line || 0) * v.u; color: v.item.line_colour || "#ffffff" } }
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
    Component { id: day; Words { text: Qt.formatDate(v.now, v.item.short ? "ddd d MMM" : "dddd d MMMM"); size: 34 * v.k } }
    Component {
        id: hello
        Words {
            readonly property int h: v.now.getHours()
            text: (h < 5 ? "Good night" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening") + (v.item.name !== false && v.feeds.name ? ", " + v.feeds.name : "")
            size: 40 * v.k
        }
    }
    function filled(t) {      // {name}, {time}, {date}, {day} and {battery} in your own words
        const b = v.feeds.battery || {}
        return t.replace(/[{](name|time|date|day|battery)[}]/g, (_all, what) => what === "name" ? v.feeds.name || "" : what === "time" ? Qt.formatTime(now, "HH:mm")
            : what === "date" ? Qt.formatDate(now, "d MMMM") : what === "day" ? Qt.formatDate(now, "dddd") : b.battery === undefined || b.battery === null ? "" : b.battery + "%")
    }
    Component { id: words; Words { text: v.filled(v.item.text || " "); size: 40 * v.k } }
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
                mirror: !!v.item.flip
                smooth: true; mipmap: true
                visible: !v.item.round
            }
            Rectangle { id: shape; anchors.fill: parent; radius: Math.min(width, height) * (v.item.round || 0) / 100; visible: false; layer.enabled: true }
            MultiEffect { anchors.fill: parent; source: art; visible: !!v.item.round; maskEnabled: true; maskSource: shape; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
            Rectangle { anchors.fill: parent; radius: shape.radius; color: "transparent"; visible: !!v.item.line; border { width: (v.item.line || 0) * v.u; color: v.item.line_colour || "#ffffff" } }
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
    Component { id: weatherLine; Words { readonly property var w: v.feeds.weather || ({}); text: w.ok ? w.icon + " " + w.temp + "  " + w.text : " "; size: 30 * v.k } }
    Component { id: battery; BatteryView { width: implicitWidth; height: implicitHeight; info: v.feeds.battery || ({}) } }
    Component {
        id: batteryLine
        Words {
            readonly property var b: v.feeds.battery || ({})
            text: b.battery === undefined || b.battery === null ? " " : (b.charging ? "⚡ " : "🔋 ") + b.battery + "%"
            size: 26 * v.k
        }
    }
    Component { id: music; NowPlayingView { width: implicitWidth; height: implicitHeight; info: v.feeds.music || ({}) } }
    Component { id: calendar; CalendarView { width: implicitWidth; height: implicitHeight; today: v.now } }
}
