// Battery card: a big battery that fills with the accent colour.
import QtQuick
import QtQuick.Layouts

Card {
    id: v
    property var info: ({})
    readonly property bool has: info.battery !== null && info.battery !== undefined
    readonly property int level: has ? info.battery : 0
    readonly property bool low: level <= 15 && !info.charging
    implicitWidth: 250; implicitHeight: 130
    RowLayout {
        anchors.fill: parent; spacing: 18
        Item {
            Layout.preferredWidth: 92; Layout.preferredHeight: 46
            Rectangle {
                id: shell
                width: 84; height: 46; radius: 13
                color: Theme.well; border.color: "#40ffffff"; border.width: 2
                Rectangle {
                    x: 5; y: 5; height: parent.height - 10; radius: 8
                    visible: v.has
                    width: Math.max(10, (parent.width - 10) * v.level / 100)
                    Behavior on width { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } }
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: v.low ? Theme.bad : Theme.accent }
                        GradientStop { position: 1.0; color: v.low ? Theme.bad : Theme.accent2 }
                    }
                }
                Text { anchors.centerIn: parent; visible: v.has && !!v.info.charging; text: "⚡"; font.pixelSize: 20 }
            }
            Rectangle { x: 86; anchors.verticalCenter: shell.verticalCenter; width: 5; height: 16; radius: 2.5; color: "#40ffffff" }
        }
        ColumnLayout {
            Layout.fillWidth: true; spacing: 0
            Text { text: v.has ? v.level + "%" : "–"; color: Theme.ink; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Bold }
            Text {
                Layout.fillWidth: true
                text: !v.has ? "No battery" : v.info.charging ? (v.level >= 99 ? "Full" : "Charging") : v.low ? "Plug it in soon" : "On battery"
                color: v.low && v.has ? Theme.bad : Theme.soft; font.family: Theme.font; font.pixelSize: 13; elide: Text.ElideRight
            }
        }
    }
}
