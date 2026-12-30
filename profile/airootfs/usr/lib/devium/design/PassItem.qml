// KDE's password box in the editor, as it will look on the real lock screen (org.devium.lock/contents/ui/KdeBox.qml paints the real one).
import QtQuick
import org.devium.widgets

Item {
    id: v
    property var item: ({})
    property var feeds: ({})
    property real u: 1
    readonly property bool own: item.look === "own"
    readonly property color ink: own ? item.ink : "#ffffff"
    width: (own ? item.width : 340) * u
    height: (own ? item.height : 40) * u
    opacity: (item.opacity || 100) / 100
    LockItem { visible: !v.own || v.item.person; item: ({type: "me", size: 75, round: 50, line: 0}); feeds: v.feeds; u: v.u; move: false
               anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.top; bottomMargin: 58 * v.u } }
    Text { visible: !v.own || v.item.person; text: v.feeds.name || ""; color: v.ink; font.pixelSize: Math.max(5, 24 * v.u); anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.top; bottomMargin: 16 * v.u } }
    Rectangle {
        anchors.fill: parent
        radius: v.own ? Math.min(width, height) * v.item.round / 100 : 6 * v.u
        color: v.own ? Qt.alpha(v.item.colour, 1 - v.item.see / 100) : "#c0202428"
        border { width: v.own ? v.item.line * v.u : Math.max(1, v.u); color: v.own ? v.item.line_colour : "#70ffffff" }
        Text {
            anchors { fill: parent; leftMargin: 18 * v.u; rightMargin: 18 * v.u }
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: v.own && v.item.align === "center" ? Text.AlignHCenter : Text.AlignLeft
            text: v.own ? v.item.text : "Password"
            opacity: 0.7
            color: v.ink; font.family: v.own ? v.item.font : Theme.font; font.pixelSize: Math.max(5, (v.own ? v.item.height * 0.42 : 18) * v.u)
        }
        Text { visible: !v.own || v.item.arrow; text: "›"; color: v.ink; font.pixelSize: parent.height * 0.8; anchors { right: parent.right; rightMargin: 14 * v.u; verticalCenter: parent.verticalCenter } }
    }
    Row {
        visible: !v.own || v.item.buttons
        spacing: 40 * v.u
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.bottom; topMargin: 70 * v.u }
        Repeater { model: ["Sleep", "Switch User"]
            Column { required property string modelData; spacing: 6 * v.u
                Rectangle { width: 44 * v.u; height: width; radius: width / 2; color: "#40ffffff"; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: parent.modelData; color: v.ink; font.pixelSize: Math.max(4, 15 * v.u) } } }
    }
}
