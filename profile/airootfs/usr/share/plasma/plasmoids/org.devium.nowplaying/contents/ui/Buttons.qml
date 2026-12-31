// Back, play and next.
import QtQuick
import org.kde.kirigami as Kirigami

Grid {
    id: me
    property bool playing: false
    property bool canBack: true
    property bool canNext: true
    property bool only: false            // only play
    property bool upright: false
    property real size: 28
    property color ink: Kirigami.Theme.textColor
    signal control(string what)
    columns: upright ? 1 : 3
    Repeater {
        model: me.only ? ["playpause"] : ["previous", "playpause", "next"]
        Item {
            id: one
            required property string modelData
            readonly property bool can: modelData === "previous" ? me.canBack : modelData === "next" ? me.canNext : true
            width: me.size; height: me.size
            opacity: can ? 1 : 0.35
            Accessible.role: Accessible.Button
            Accessible.name: ({previous: "Previous song", next: "Next song"})[modelData] ?? (me.playing ? "Pause" : "Play")
            Accessible.onPressAction: me.control(modelData)
            Rectangle { anchors.fill: parent; radius: width / 2; color: me.ink; opacity: area.pressed ? 0.25 : area.containsMouse && one.can ? 0.14 : 0 }
            Kirigami.Icon {
                anchors.centerIn: parent
                width: Math.round(parent.width * 0.66); height: width
                isMask: true
                color: me.ink
                source: one.modelData === "previous" ? "media-skip-backward-symbolic" : one.modelData === "next" ? "media-skip-forward-symbolic"
                        : me.playing ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
            }
            MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; enabled: one.can; onClicked: me.control(one.modelData) }
        }
    }
}
