// Growing icons: the icons in the dock grow under your mouse, like on a Mac, with the name riding on top (made for the
// "Magnify" dock styles, see devium-dock). It takes no room itself: it makes the icons KDE's own dock widgets draw bigger.
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    readonly property bool works: Plasmoid.location === PlasmaCore.Types.BottomEdge
    readonly property int room: Plasmoid.configuration.room      // the dock is this much higher than it looks
    readonly property int grow: Plasmoid.configuration.grow      // how far icons stick out above what you see
    readonly property bool names: works && room >= grow + 24      // is there room for the name?
    readonly property var growing: ["org.kde.plasma.kickoff", "org.kde.plasma.icontasks", "org.kde.plasma.trash"]
    property Item row: null                   // the layout that holds every widget of the dock
    property var icons: []                    // [{icon, item, size, move, task, applet}]
    property var under: null                  // the one under the mouse
    property real mouse: -1
    property real amount: 0                   // 0: at rest, 1: fully grown; in between while the mouse comes and goes
    Behavior on amount { enabled: Kirigami.Units.longDuration > 1; NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
    onAmountChanged: draw()
    onMouseChanged: draw()

    Component { id: sizer; Scale {} }
    Component { id: mover; Translate {} }

    function plugin(child) {
        const a = child.applet
        return a && a.plasmoid ? a.plasmoid.pluginName : ""
    }
    function findRow() {
        let up = root
        while (up && !(up.parent && Array.from(up.parent.children).filter(c => plugin(c) !== "").length > 1)) up = up.parent
        row = up ? up.parent : null
        if (row) hover.parent = row.parent      // next to it: inside it, it would be one more widget in the dock
        return row
    }
    // the icons themselves: an app's icon sits in a box together with its badge, so the box grows
    function look(item, out, applet, task) {
        if (!item.visible || item.width <= 0) return
        if (/^Task(_|\()/.test(item.toString())) task = item
        if (/^Icon(_|\()/.test(item.toString()) && item.width >= 16 && item.source !== undefined) {
            out.push({icon: item, item: /Loader/.test(item.parent.toString()) ? item.parent : item, applet: applet, task: task})
            return
        }
        for (const c of item.children) look(c, out, applet, task)
    }
    function collect() {
        if (!row && !findRow()) return
        const found = []
        for (const c of row.children) if (growing.indexOf(plugin(c)) >= 0 && c.visible) look(c, found, c.applet, null)
        for (const f of found) {
            const old = icons.find(i => i.item === f.item)
            f.size = old ? old.size : sizer.createObject(f.item)
            f.move = old ? old.move : mover.createObject(f.item)
            if (!old) f.item.transform = [f.size, f.move]
        }
        icons = found
        // Plasma lets a widget have only so much room above it: put the clock and the Wi-Fi icon back in the middle
        for (const c of row.children) {
            if (!works || plugin(c) === "" || growing.indexOf(plugin(c)) >= 0 || c.y < 5) continue
            if (!c.transform.length) c.transform = [mover.createObject(c)]
            c.transform[0].y = (row.height + room) / 2 - c.y - c.height / 2
        }
        draw()
    }
    // KDE picks icon sizes in steps, and the room above the dock puts some on another step: at rest all are equally big
    function restSize(i) {
        const space = row.height - room - 8, drawn = i.icon.paintedHeight
        if (!works || !(drawn > 0)) return 1
        return [96, 64, 48, 32, 22, 16].find(s => s <= space) / drawn
    }
    function draw() {
        let best = null, nearest = 1e9
        for (const i of icons) {
            if (!i.item || !i.size) continue
            const at = i.item.mapToItem(row, i.item.width / 2, 0).x, off = Math.abs(at - mouse), rest = restSize(i), w = (i.icon.paintedHeight || i.item.height) * rest
            const far = off / (w * 2.4)
            const near = works && amount > 0 && far < 1 ? Math.pow(Math.cos(far * Math.PI / 2), 2) : 0
            i.size.origin.x = i.item.width / 2
            // grows from its bottom edge; at rest it sits in the middle of the part of the dock you see
            const drawn = i.icon.paintedHeight || i.item.height, bottom = (i.item.height + drawn) / 2
            i.size.origin.y = bottom
            i.move.y = works ? (row.height + room + drawn * rest) / 2 - i.item.parent.mapToItem(row, 0, i.item.y).y - bottom : 0
            i.size.xScale = i.size.yScale = rest * (1 + grow / w * amount * near)
            if (off < nearest && off < w * 1.1) { best = i; nearest = off }
        }
        if ((under ? under.item : null) !== (best ? best.item : null)) under = best
        name.follow()
    }
    function nameOf(i) {
        if (!i) return ""
        const m = i.task ? i.task.model : null
        return m ? m.AppName || m.display || "" : i.applet.plasmoid.title
    }
    // app icons come and go: KDE's list of them says when
    function follow() {
        if (!row && !findRow()) { again.restart(); return }
        const lists = []
        const seek = (item) => { if (/^TaskList/.test(item.toString())) lists.push(item); else for (const c of item.children) seek(c) }
        for (const c of row.children) if (plugin(c) === "org.kde.plasma.icontasks") {
            c.applet.plasmoid.constraintHints = 0      // or KDE makes the apps as high as the dock with the invisible room
            seek(c)
        }
        for (const l of lists) l.childrenChanged.connect(() => soon.restart())
        soon.restart()
        if (!lists.length) again.restart()
    }
    Timer { id: soon; interval: 60; onTriggered: root.collect() }
    Timer { id: again; interval: 300; running: true; onTriggered: root.follow() }

    // KDE's own pop-up with the name would say it twice. Open apps keep theirs: it shows their windows.
    Binding {
        target: root.under && root.under.task && root.under.task.model.IsLauncher ? root.under.task : null
        property: "active"
        value: false
        when: root.names && target !== null
    }

    Item {
        id: hover
        x: root.row ? root.row.x : 0
        y: root.row ? root.row.y : 0
        width: root.row ? root.row.width : 0
        height: root.row ? root.row.height : 0
        z: 1000
        HoverHandler {
            onHoveredChanged: {
                if (hovered) root.collect()
                root.amount = hovered ? 1 : 0
            }
            onPointChanged: if (hovered) root.mouse = point.position.x
        }
        Rectangle {
            id: name
            readonly property string says: root.nameOf(root.under)
            function follow() {
                if (!root.under || !root.names) return
                const i = root.under.item, top = i.mapToItem(hover, i.width / 2, (i.height - (root.under.icon.paintedHeight || i.height)) / 2)
                x = Math.max(-hover.x, Math.min(hover.width + hover.x - width, top.x - width / 2))
                y = top.y - height - 3
            }
            onWidthChanged: follow()
            visible: root.names && opacity > 0 && says !== ""
            opacity: root.under ? root.amount : 0
            width: Math.min(text.implicitWidth, 260) + 20
            height: 24
            radius: 8
            color: Qt.alpha(Kirigami.Theme.backgroundColor, 0.94)
            border.width: 1
            border.color: Qt.alpha(Kirigami.Theme.textColor, 0.16)
            Text {
                id: text
                anchors.centerIn: parent
                width: Math.min(implicitWidth, 260)
                elide: Text.ElideRight
                textFormat: Text.PlainText
                text: name.says
                color: Kirigami.Theme.textColor
                font: Kirigami.Theme.defaultFont
            }
        }
    }
    Component.onDestruction: {
        for (const i of icons) if (i.item) i.item.transform = []
        if (row) for (const c of row.children) if (c.transform.length) c.transform = []
        hover.destroy()
    }
}
