import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasma5support as Plasma5Support

ColumnLayout {
    property string cfg_Design
    property var configDialog
    property var wallpaperConfiguration
    Plasma5Support.DataSource { id: opener; engine: "executable"; onNewData: source => disconnectSource(source) }
    QQC2.Label { Layout.fillWidth: true; wrapMode: Text.WordWrap; text: "Clock, widgets, pictures and colours: design it in Devium Tools." }
    QQC2.Button { text: "Design it…"; icon.name: "configure"; onClicked: opener.connectSource("devium-tools yours") }
    Item { Layout.fillHeight: true }
}
