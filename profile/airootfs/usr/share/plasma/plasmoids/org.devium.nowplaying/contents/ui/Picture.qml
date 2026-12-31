// The cover with round corners, or a note when the song has none.
import QtQuick
import org.kde.kirigami as Kirigami
import org.devium.widgets

Item {
    id: me
    property string art: ""
    property real round: 8
    Rectangle {
        anchors.fill: parent
        radius: me.round
        visible: test.status !== Image.Ready
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Theme.accent }
            GradientStop { position: 1.0; color: Theme.accent2 }
        }
        Text { anchors.centerIn: parent; text: "♪"; color: "#1b2026"; font.pixelSize: Math.min(parent.width, parent.height) * 0.5; font.weight: Font.Bold }
    }
    Image { id: test; visible: false; source: me.art; asynchronous: true; sourceSize: Qt.size(64, 64) }      // is there a picture?
    Kirigami.ShadowedImage {
        anchors.fill: parent
        visible: test.status === Image.Ready
        source: me.art
        radius: me.round
        fillMode: Image.PreserveAspectCrop
        mipmap: true
        color: "transparent"
    }
}
