// Calendar card: this month, with today in the accent colour. Click the arrows (or scroll) for other months.
import QtQuick
import QtQuick.Layouts

Card {
    id: v
    property date today: new Date()
    property int step: 0            // months away from this one
    readonly property date shown: new Date(today.getFullYear(), today.getMonth() + step, 1)
    readonly property int firstDay: Qt.locale().firstDayOfWeek      // 0 = Sunday, 1 = Monday, what your language uses
    readonly property int lead: (shown.getDay() - firstDay + 7) % 7
    readonly property int days: new Date(shown.getFullYear(), shown.getMonth() + 1, 0).getDate()
    implicitWidth: 290; implicitHeight: 292
    Timer { interval: 30000; running: true; repeat: true
            onTriggered: { var n = new Date(); if (n.getDate() !== v.today.getDate()) { v.today = n; v.step = 0 } } }

    component Arrow: Text {
        signal hit()
        color: area.containsMouse ? Theme.ink : Theme.subtle
        font.pixelSize: 20; font.family: Theme.font
        MouseArea { id: area; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.hit() }
    }
    WheelHandler { onWheel: (e) => { v.step += e.angleDelta.y > 0 ? -1 : 1 } }

    ColumnLayout {
        anchors.fill: parent; spacing: 6
        RowLayout {
            Layout.fillWidth: true; spacing: 12
            Text {
                Layout.fillWidth: true
                text: Qt.locale().standaloneMonthName(v.shown.getMonth()) + " " + v.shown.getFullYear()
                color: Theme.ink; font.family: Theme.font; font.pixelSize: 17; font.weight: Font.Bold; elide: Text.ElideRight
                MouseArea { anchors.fill: parent; onClicked: v.step = 0 }
            }
            Arrow { text: "‹"; onHit: v.step-- }
            Arrow { text: "›"; onHit: v.step++ }
        }
        Grid {
            id: grid
            Layout.fillWidth: true; Layout.fillHeight: true
            columns: 7
            readonly property real cw: width / 7
            readonly property real ch: height / 7
            Repeater {
                model: 7
                Item {
                    width: grid.cw; height: grid.ch
                    Text {
                        anchors.centerIn: parent
                        text: Qt.locale().standaloneDayName((index + v.firstDay) % 7, Locale.ShortFormat).substring(0, 2)
                        color: Theme.subtle; font.family: Theme.font; font.pixelSize: 11; font.weight: Font.DemiBold
                    }
                }
            }
            Repeater {
                model: 42
                Item {
                    readonly property int day: index - v.lead + 1
                    readonly property bool now: v.step === 0 && day === v.today.getDate()
                    width: grid.cw; height: grid.ch
                    Rectangle {
                        visible: parent.now
                        anchors.centerIn: parent
                        width: Math.min(parent.width, parent.height) - 2; height: width; radius: width / 2
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: Theme.accent }
                            GradientStop { position: 1.0; color: Theme.accent2 }
                        }
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: parent.day > 0 && parent.day <= v.days
                        text: parent.day
                        color: !parent.now ? Theme.soft : Theme.accent.hslLightness > 0.55 ? "#1b2026" : "#ffffff"
                        font.family: Theme.font; font.pixelSize: 13; font.weight: parent.now ? Font.Bold : Font.Normal
                    }
                }
            }
        }
    }
}
