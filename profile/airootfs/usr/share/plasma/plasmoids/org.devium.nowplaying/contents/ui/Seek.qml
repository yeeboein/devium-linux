// How far the song is. Click or drag to go somewhere else in it.
import QtQuick
import org.devium.widgets

Item {
    id: me
    property var root: null
    readonly property real part: area.pressed ? area.to : root.length > 0 ? Math.min(1, root.now / root.length) : 0
    implicitHeight: 12
    Rectangle {
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width; height: area.containsMouse || area.pressed ? 6 : 4; radius: height / 2
        color: "#33ffffff"
        Rectangle { height: parent.height; width: parent.width * me.part; radius: height / 2; color: Theme.accent }
    }
    MouseArea {
        id: area
        property real to: 0
        function aim(x) { to = Math.max(0, Math.min(1, x / width)) }
        anchors.fill: parent
        hoverEnabled: true
        preventStealing: true
        enabled: !!me.root.info.canSeek
        cursorShape: Qt.PointingHandCursor
        onPressed: mouse => aim(mouse.x)
        onPositionChanged: mouse => { if (pressed) aim(mouse.x) }
        onReleased: me.root.seek(to * me.root.length)
    }
}
