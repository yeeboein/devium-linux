// Dock gap: an empty space that splits the dock into islands. The first gap in a dock draws a rounded shape
// behind each group of widgets between the gaps (made for the "Islands" dock styles, see devium-dock).
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property int gap: 34
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground

    fullRepresentation: Item {
        id: view
        Layout.minimumWidth: root.vertical ? 0 : root.gap
        Layout.maximumWidth: root.vertical ? Infinity : root.gap
        Layout.preferredWidth: root.gap
        Layout.minimumHeight: root.vertical ? root.gap : 0
        Layout.maximumHeight: root.vertical ? root.gap : Infinity
        Layout.preferredHeight: root.gap

        property Item row: null        // the layout that holds every widget of the dock
        property var islands: []

        function pluginOf(child) {
            const a = child.applet
            return a && a.plasmoid ? a.plasmoid.pluginName : ""
        }
        function update() {
            if (!row) {
                let up = root
                while (up && !(up.parent && Array.from(up.parent.children).filter(c => pluginOf(c) !== "").length > 1)) up = up.parent
                if (!up) return
                row = up.parent
                shapes.parent = row.parent
            }
            const v = root.vertical
            const cells = Array.from(row.children).filter(c => pluginOf(c) !== "" && c.visible && c.width > 0 && c.height > 0)
                               .sort((a, b) => v ? a.y - b.y : a.x - b.x)
            const gaps = cells.filter(c => pluginOf(c) === "org.devium.dockgap")
            const found = []
            if (gaps.length && gaps[0].applet === root) {
                let from = null, to = null
                const close = () => { if (from !== null) found.push({from: from, to: to}); from = null }
                for (const c of cells) {
                    if (pluginOf(c) === "org.devium.dockgap") { close(); continue }
                    if (from === null) from = v ? c.y : c.x
                    to = v ? c.y + c.height : c.x + c.width
                }
                close()
            }
            if (JSON.stringify(found) !== JSON.stringify(islands)) islands = found
        }
        // widgets come, go and grow (a new app opens): a light check keeps the shapes in place
        Timer { interval: 250; running: true; repeat: true; triggeredOnStart: true; onTriggered: view.update() }

        Item {
            id: shapes
            z: -1
            Repeater {
                model: view.islands
                Rectangle {
                    required property var modelData
                    readonly property int pad: 12
                    readonly property real across: view.row ? (root.vertical ? view.row.parent.width : view.row.parent.height) : 0
                    x: root.vertical ? 0 : (view.row ? view.row.x : 0) + modelData.from - pad
                    y: root.vertical ? (view.row ? view.row.y : 0) + modelData.from - pad : 0
                    width: root.vertical ? across : modelData.to - modelData.from + pad * 2
                    height: root.vertical ? modelData.to - modelData.from + pad * 2 : across
                    function round(own) { return Math.min(width, height) / 2 * (own < 0 ? Plasmoid.configuration.corners : own) / 100 }
                    radius: round(-1)
                    topLeftRadius: round(Plasmoid.configuration.corner_tl)
                    topRightRadius: round(Plasmoid.configuration.corner_tr)
                    bottomLeftRadius: round(Plasmoid.configuration.corner_bl)
                    bottomRightRadius: round(Plasmoid.configuration.corner_br)
                    color: Qt.alpha(Plasmoid.configuration.fill, Plasmoid.configuration.alpha)
                    border.width: 1
                    border.color: Qt.alpha(Plasmoid.configuration.line, Plasmoid.configuration.lineAlpha)
                }
            }
        }
        Component.onDestruction: shapes.destroy()
    }
}
