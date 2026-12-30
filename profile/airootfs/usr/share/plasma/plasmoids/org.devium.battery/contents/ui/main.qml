import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.devium.widgets
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: Plasmoid.formFactor === PlasmaCore.Types.Planar ? fullRepresentation : compactRepresentation
    // the accent colour picked in Devium Tools > Make it yours (KDE's highlight colour)
    Binding { target: Theme; property: "accent"; value: Kirigami.Theme.highlightColor }
    property var info: ({})
    P5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: []
        onNewData: (source, d) => { disconnectSource(source); root.got(source, d["stdout"] || "") }
    }
    function run(args) { exec.connectSource("/usr/lib/devium/widget-data " + args) }
    function got(src, out) { try { root.info = JSON.parse(out) } catch (e) {} }
    Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true; onTriggered: root.run("sys") }
    toolTipMainText: "Battery"
    toolTipSubText: (info.battery || 0) + "%"
    fullRepresentation: BatteryView {
        Layout.minimumWidth: 250; Layout.minimumHeight: 130
        Layout.preferredWidth: 250; Layout.preferredHeight: 130
        info: root.info
    }
}
