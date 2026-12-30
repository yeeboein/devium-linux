// A picture of your own in the dock (Devium Tools > Dock). GIFs move.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground

    fullRepresentation: Item {
        id: view
        readonly property real shape: picture.implicitHeight > 0 ? picture.implicitWidth / picture.implicitHeight : 1
        readonly property real length: root.upright ? width / shape : height * shape
        Layout.minimumWidth: root.upright ? 0 : Math.max(8, Math.min(length, 600) * Plasmoid.configuration.size / 100)
        Layout.preferredWidth: Layout.minimumWidth
        Layout.maximumWidth: root.upright ? Infinity : Layout.minimumWidth
        Layout.minimumHeight: root.upright ? Math.max(8, Math.min(length, 600) * Plasmoid.configuration.size / 100) : 0
        Layout.preferredHeight: Layout.minimumHeight
        Layout.maximumHeight: root.upright ? Layout.minimumHeight : Infinity
        AnimatedImage {
            id: picture
            anchors.centerIn: parent
            width: parent.width * (root.upright ? Plasmoid.configuration.size / 100 : 1)
            height: parent.height * (root.upright ? 1 : Plasmoid.configuration.size / 100)
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
            source: Plasmoid.configuration.picture ? "file://" + encodeURI(Plasmoid.configuration.picture).replace(/#/g, "%23").replace(/\?/g, "%3F") : ""
        }
    }
}
