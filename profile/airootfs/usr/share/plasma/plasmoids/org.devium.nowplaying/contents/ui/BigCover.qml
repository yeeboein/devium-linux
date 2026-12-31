// On the desktop, big: the cover fills it, the song and the buttons are on top.
import QtQuick
import QtQuick.Layouts
import org.devium.widgets

Item {
    id: v
    property var root: null
    readonly property var info: root.info
    readonly property bool active: !!info.title
    Picture { anchors.fill: parent; art: v.info.art || ""; round: Theme.radius }
    Rectangle {      // dark at the bottom, so you can read it on any cover
        anchors.fill: parent
        radius: Theme.radius
        gradient: Gradient {
            GradientStop { position: 0.35; color: "transparent" }
            GradientStop { position: 0.75; color: "#b3101418" }
            GradientStop { position: 1.0; color: "#e6101418" }
        }
    }
    ColumnLayout {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 16; bottomMargin: 10 }
        spacing: 2
        Text { Layout.fillWidth: true; visible: text !== ""; text: v.root.lyric; textFormat: Text.PlainText; color: Theme.accent; wrapMode: Text.WordWrap; maximumLineCount: 2
               elide: Text.ElideRight; font.family: Theme.font; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.bottomMargin: 4 }
        Text { Layout.fillWidth: true; text: v.active ? v.info.title : "Nothing is playing"; textFormat: Text.PlainText; color: Theme.ink; elide: Text.ElideRight
               font.family: Theme.font; font.pixelSize: 18; font.weight: Font.Bold }
        Text { Layout.fillWidth: true; visible: text !== ""; text: v.info.artist || ""; textFormat: Text.PlainText; color: Theme.soft; elide: Text.ElideRight
               font.family: Theme.font; font.pixelSize: 13 }
        Seek { root: v.root; visible: v.active; Layout.fillWidth: true; Layout.topMargin: 4 }
        Buttons {
            visible: v.active
            ink: Theme.ink
            size: 38
            spacing: 6
            playing: v.info.status === "Playing"
            canBack: v.root.canBack; canNext: v.root.canNext
            onControl: what => v.root.control(what)
            Layout.alignment: Qt.AlignHCenter
        }
    }
}
