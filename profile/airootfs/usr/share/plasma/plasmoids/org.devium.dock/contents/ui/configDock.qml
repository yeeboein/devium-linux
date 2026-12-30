// KDE's settings window for "Dock" only shows the way to the real one
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.plasma.plasma5support as Plasma5Support

KCM.SimpleKCM {
    property string cfg_options
    property var cfg_launchers
    Plasma5Support.DataSource { id: opener; engine: "executable"; onNewData: source => disconnectSource(source) }
    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: "Size, place, colours, pictures, how the icons grow and much more: it is all in the Dock page of Devium Tools."
        }
        QQC2.Button {
            text: "Customise the dock…"
            icon.name: "configure"
            onClicked: opener.connectSource("devium-tools dock")
        }
    }
}
