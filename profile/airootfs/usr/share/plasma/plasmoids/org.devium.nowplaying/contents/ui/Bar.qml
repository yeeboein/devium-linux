// In a panel or dock: the cover, the song and the buttons. Click for the big one, middle click to pause, scroll for the volume.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.devium.widgets

MouseArea {
    id: bar
    property var host: null
    readonly property var o: Plasmoid.configuration
    readonly property var info: host.info
    readonly property bool active: !!info.title
    readonly property bool playing: info.status === "Playing"
    readonly property bool upright: host.upright
    readonly property real thick: upright ? width : height
    readonly property real pad: Math.max(2, Math.round(thick * 0.1))
    readonly property real side: Math.min(thick - 2 * pad, 64)
    readonly property bool two: height >= 38            // room for two lines of text
    readonly property bool words: o.text && active && !upright
    readonly property real along: upright ? things.implicitHeight : things.implicitWidth
    Layout.minimumWidth: upright ? 0 : along + 2 * pad
    Layout.preferredWidth: Layout.minimumWidth
    Layout.maximumWidth: upright ? Infinity : Layout.minimumWidth
    Layout.minimumHeight: upright ? along + 2 * pad : 0
    Layout.preferredHeight: Layout.minimumHeight
    Layout.maximumHeight: upright ? Layout.minimumHeight : Infinity
    acceptedButtons: Qt.LeftButton | Qt.MiddleButton
    hoverEnabled: true
    onClicked: mouse => { if (mouse.button === Qt.MiddleButton) host.control("playpause"); else host.expanded = !host.expanded }
    property int turned: 0
    onWheel: wheel => {
        turned += wheel.angleDelta.y
        const steps = Math.trunc(turned / 120)
        if (steps) { turned -= steps * 120; host.louder(steps * 0.05) }
    }
    Accessible.role: Accessible.Button
    Accessible.name: active ? info.title + (info.artist ? ", " + info.artist : "") : "Nothing is playing"
    Accessible.onPressAction: host.expanded = !host.expanded

    GridLayout {
        id: things
        anchors.centerIn: parent
        flow: bar.upright ? GridLayout.TopToBottom : GridLayout.LeftToRight
        rows: bar.upright ? 9 : 1
        columns: bar.upright ? 1 : 9
        rowSpacing: bar.pad; columnSpacing: Math.max(6, bar.pad)
        Picture {
            visible: bar.active && (bar.o.cover || !bar.words && bar.o.buttons === "none")      // never nothing at all
            art: bar.info.art || ""
            round: Math.round(bar.side * 0.22)
            Layout.preferredWidth: bar.side; Layout.preferredHeight: bar.side
            Layout.alignment: Qt.AlignCenter
        }
        Kirigami.Icon {
            visible: !bar.active
            source: "emblem-music-symbolic"
            opacity: 0.7
            Layout.preferredWidth: Math.min(bar.side, 26); Layout.preferredHeight: Layout.preferredWidth
            Layout.alignment: Qt.AlignCenter
        }
        Column {
            visible: bar.words
            Layout.alignment: Qt.AlignVCenter
            Layout.preferredWidth: Math.min(bar.o.widest, Math.ceil(Math.max(title.implicitWidth, bar.two ? artist.implicitWidth : 0)))
            Text {
                id: title
                width: parent.width
                text: bar.two || !bar.info.artist ? bar.info.title || "" : bar.info.title + " – " + bar.info.artist
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: Kirigami.Theme.textColor
                font.family: Kirigami.Theme.defaultFont.family
                font.pixelSize: bar.two ? Math.min(14, Math.round(bar.height * 0.27)) : Math.min(13, Math.round(bar.height * 0.5))
                font.weight: Font.DemiBold
            }
            Text {
                id: artist
                visible: bar.two && text !== ""
                width: parent.width
                text: bar.info.artist || ""
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: Kirigami.Theme.textColor
                opacity: 0.7
                font.family: Kirigami.Theme.defaultFont.family
                font.pixelSize: Math.min(12, Math.round(bar.height * 0.23))
            }
        }
        Buttons {
            visible: bar.active && bar.o.buttons !== "none"
            only: bar.o.buttons === "play"
            upright: bar.upright
            size: Math.min(30, bar.side)
            playing: bar.playing
            canBack: bar.host.canBack; canNext: bar.host.canNext
            onControl: what => bar.host.control(what)
            Layout.alignment: Qt.AlignCenter
        }
    }
    Rectangle {      // how far the song is
        visible: bar.o.line && bar.active && !bar.upright && bar.host.length > 0
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: bar.pad; bottomMargin: 1 }
        width: (parent.width - 2 * bar.pad) * Math.min(1, bar.host.now / Math.max(1, bar.host.length))
        height: 2; radius: 1
        color: Theme.accent
    }
}
