// On the desktop, small: one row.
import QtQuick
import QtQuick.Layouts
import org.devium.widgets

Card {
    id: v
    property var root: null
    readonly property var info: root.info
    readonly property bool active: !!info.title
    glow: false
    RowLayout {
        anchors.fill: parent
        anchors.margins: -8
        spacing: 12
        Picture { art: v.info.art || ""; round: 10; Layout.fillHeight: true; Layout.preferredWidth: height }
        ColumnLayout {
            spacing: 1
            Text { Layout.fillWidth: true; text: v.active ? v.info.title : "Nothing is playing"; textFormat: Text.PlainText; color: Theme.ink; elide: Text.ElideRight
                   font.family: Theme.font; font.pixelSize: 15; font.weight: Font.DemiBold }
            Text { Layout.fillWidth: true; visible: text !== ""; text: v.info.artist || ""; textFormat: Text.PlainText; color: Theme.soft; elide: Text.ElideRight
                   font.family: Theme.font; font.pixelSize: 12 }
            Seek { root: v.root; visible: v.active; Layout.fillWidth: true; Layout.topMargin: 3 }
        }
        Buttons {
            visible: v.active
            ink: Theme.ink
            size: 34
            playing: v.info.status === "Playing"
            canBack: v.root.canBack; canNext: v.root.canNext
            onControl: what => v.root.control(what)
        }
    }
}
