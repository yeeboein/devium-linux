// One icon: the small one on the dock, and the big one over it
import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

Item {
    id: face
    property var dock: null
    property var of: null          // {picture, mask, says, number, part, loud, model}
    property real size: 0          // at rest, the longest side
    property real flat: 1          // how high it is (from the edge of the screen), as a part of its longest side
    property real now: 0
    property real more: 0          // how much bigger it can get
    property real near: 0
    property real along: 0
    property real across: 0
    property real up: 0            // lifted off the panel
    property real hop: 0
    property real faded: 0
    readonly property real off: up + hop
    readonly property bool still: anchors.centerIn !== undefined && anchors.centerIn !== null
    readonly property bool starts: !!(of && of.model && of.model.IsStartup)
    function jump() { hopping.restart() }
    SequentialAnimation {
        id: hopping
        NumberAnimation { target: face; property: "hop"; to: 9; duration: 110; easing.type: Easing.OutQuad }
        NumberAnimation { target: face; property: "hop"; to: 0; duration: 260; easing.type: Easing.OutBounce }
    }
    opacity: 1 - faded
    width: now
    height: now
    z: near
    // it grows away from the edge of the screen
    x: still || !dock ? 0 : !dock.upright ? dock.big.left + along - now / 2
       : dock.big.left + (dock.edge === PlasmaCore.Types.LeftEdge ? across - size * flat / 2 - now * (1 - flat) / 2 + off : across + size * flat / 2 - now * (1 + flat) / 2 - off)
    y: still || !dock ? 0 : dock.upright ? dock.big.top + along - now / 2
       : dock.big.top + (dock.edge === PlasmaCore.Types.TopEdge ? across - size * flat / 2 - now * (1 - flat) / 2 + off : across + size * flat / 2 - now * (1 + flat) / 2 - off)

    Kirigami.Icon {
        id: picture
        property real bump: 0
        width: Math.ceil(face.size) + face.more
        height: width
        scale: width > 0 ? face.now / width : 1
        transformOrigin: Item.TopLeft
        y: bump
        roundToIconSize: false
        animated: false
        source: face.of && face.of.picture !== undefined ? face.of.picture : ""
        isMask: !!(face.of && face.of.mask)
        Kirigami.Theme.inherit: false
        Kirigami.Theme.textColor: face.dock ? face.dock.ink : "#ffffff"
        opacity: face.of && face.of.model && face.of.model.IsMinimized ? 0.75 : 1
        // while an app starts
        readonly property string way: face.starts && face.dock && face.dock.moves ? face.dock.o.starting : "none"
        SequentialAnimation on bump {
            running: picture.way === "bounce"
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { to: -Math.max(4, face.now * 0.14); duration: 230; easing.type: Easing.OutQuad }
            NumberAnimation { to: 0; duration: 230; easing.type: Easing.InQuad }
        }
        SequentialAnimation on opacity {
            running: picture.way === "pulse"
            loops: Animation.Infinite
            alwaysRunToEnd: true
            NumberAnimation { to: 0.35; duration: 380; easing.type: Easing.InOutQuad }
            NumberAnimation { to: 1; duration: 380; easing.type: Easing.InOutQuad }
        }
        RotationAnimation on rotation { running: picture.way === "spin"; loops: Animation.Infinite; alwaysRunToEnd: true; from: 0; to: 360; duration: 900 }
    }
    Rectangle {      // the number of new messages
        visible: !!(face.dock && face.dock.o.badge && face.of && face.of.number > 0)
        anchors { right: parent.right; top: parent.top }
        height: face.dock ? Math.round(face.now * face.dock.o.badge_size / 100) : 0
        width: Math.max(height, number.implicitWidth + height * 0.5)
        radius: height / 2
        color: face.dock ? face.dock.o.badge_colour || face.dock.bright : "red"
        Text {
            id: number
            anchors.centerIn: parent
            text: face.of ? (face.of.number > 99 ? "99+" : face.of.number || "") : ""
            color: !face.dock ? "#ffffff" : face.dock.o.badge_colour ? face.dock.inkOn(face.dock.o.badge_colour) : face.dock.brightInk
            font.pixelSize: Math.max(8, parent.height * 0.65)
        }
    }
    Kirigami.Icon {      // it plays sound
        visible: !!(face.of && face.of.loud) && face.dock.o.speaker
        width: face.now * 0.34
        height: width
        anchors { left: parent.left; top: parent.top }
        source: "audio-volume-high-symbolic"
        roundToIconSize: false
        Kirigami.Theme.inherit: false
        Kirigami.Theme.textColor: face.dock ? face.dock.ink : "#ffffff"
    }
    Rectangle {      // how far a download or copy is
        visible: !!face.of && face.of.part >= 0
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: face.now * 0.1 }
        height: Math.max(3, face.now * 0.08)
        radius: height / 2
        color: "#80000000"
        Rectangle { width: parent.width * Math.max(0, Math.min(1, face.of ? face.of.part : 0)); height: parent.height; radius: height / 2; color: face.dock ? face.dock.bright : "white" }
    }
}
