// Growing icons: the icons on a panel grow under your mouse, like on a Mac, with the name next to them. Works on every
// panel, on every side of the screen. The panel itself stays exactly as it is: the big icons are drawn in a see-through
// window over it that lets every click through, and there is none of it while you edit the panel.
import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    readonly property bool editing: !!(Plasmoid.containment && Plasmoid.containment.corona && Plasmoid.containment.corona.editMode)
    readonly property int edge: Plasmoid.location
    readonly property bool upright: edge === PlasmaCore.Types.LeftEdge || edge === PlasmaCore.Types.RightEdge
    readonly property bool wayland: Qt.platform.pluginName.startsWith("wayland")
    readonly property bool works: !editing && layer.status === Loader.Ready && layer.item.ready && (upright || edge === PlasmaCore.Types.TopEdge || edge === PlasmaCore.Types.BottomEdge)
    readonly property var growing: ["org.kde.plasma.kickoff", "org.kde.plasma.kicker", "org.kde.plasma.kickerdash", "org.kde.plasma.icontasks",
                                    "org.kde.plasma.trash", "org.kde.plasma.icon", "org.kde.plasma.quicklaunch", "org.kde.plasma.showdesktop"]
    readonly property var panel: root.Window.window
    property Item row: null                   // the layout that holds every widget of the panel
    property var icons: []                    // [{icon, item, hide, quiet, task, applet, tip}]
    property var under: null                  // the one under the mouse
    property real mouse: -1
    property real amount: 0                   // 0: at rest, 1: fully grown; in between while the mouse comes and goes
    Behavior on amount { enabled: Kirigami.Units.longDuration > 1; NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
    onAmountChanged: draw()
    onMouseChanged: draw()
    onWorksChanged: if (!works) rest()

    Component { id: hider; Scale {} }
    Loader { id: layer; source: root.wayland ? "Layer.qml" : "X11.qml" }

    function plugin(child) {
        const a = child.applet
        return a && a.plasmoid ? a.plasmoid.pluginName : ""
    }
    function findRow() {
        let up = root
        while (up && !(up.parent && Array.from(up.parent.children).filter(c => plugin(c) !== "").length > 1)) up = up.parent
        row = up ? up.parent : null
        if (row) { watch.parent = row; colours.parent = row.parent }
        return row
    }
    // the icons themselves: an app's icon sits in a box together with its badge
    function look(item, out, applet, task, tip) {
        if (!item.visible || item.width <= 0) return
        if (/^Task(_|\()/.test(item.toString())) task = item
        if (item.mainText !== undefined && item.subText !== undefined && item.active !== undefined) tip = item
        if (/^Icon(_|\()/.test(item.toString()) && item.width >= 16 && item.source !== undefined) {
            out.push({icon: item, item: /Loader/.test(item.parent.toString()) ? item.parent : item, applet: applet, task: task, tip: tip})
            return
        }
        for (const c of item.children) look(c, out, applet, task, tip)
    }
    function collect() {
        if (!row && !findRow()) return
        const found = []
        for (const c of row.children) if (growing.indexOf(plugin(c)) >= 0 && c.visible) look(c, found, c.applet, null, null)
        for (const i of icons) if (!found.some(f => f.item === i.item)) { show(i); if (i.quiet) i.quiet.destroy() }
        for (const f of found) {
            const old = icons.find(i => i.item === f.item)
            f.hide = old ? old.hide : hider.createObject(f.item)
            f.quiet = old && old.tip === f.tip ? old.quiet : f.tip ? quiet.createObject(root, {target: f.tip}) : null
            if (old && old.quiet && old.quiet !== f.quiet) old.quiet.destroy()
            if (!old) f.item.transform = [f.hide]
        }
        icons = found
        draw()
    }
    function show(i) { if (i.item && i.hide) i.hide.xScale = 1 }
    function rest() {
        for (const i of icons) show(i)
        amount = 0
        under = null
        big.shut()
    }
    function draw() {
        if (!works || amount <= 0) {
            for (const i of icons) show(i)
            if (amount <= 0) { under = null; away.restart() }
            return
        }
        if (!big.shown) big.open()
        away.stop()
        let best = null, nearest = 1e9
        const list = []
        for (const i of icons) {
            if (!i.item || !i.hide || !i.item.visible) continue
            const size = Math.max(i.icon.paintedWidth, i.icon.paintedHeight) || Math.min(i.icon.width, i.icon.height)
            i.hide.xScale = 1      // where it is can only be seen while it isn't hidden
            const at = i.icon.mapToItem(null, i.icon.width / 2, i.icon.height / 2)
            const off = Math.abs((upright ? at.y : at.x) - mouse), far = off / (size * 2.2)
            if (off < nearest && off < size * 1.1) { best = i; nearest = off }
            const near = far < 1 ? Math.pow(Math.cos(far * Math.PI / 2), 2) : 0
            if (near > 0) list.push({of: i, x: at.x, y: at.y, size: size, more: Math.round(Math.min(size * 0.55, 36)), near: near})
            i.hide.xScale = near > 0 && big.drawn ? 0 : 1
        }
        if ((under ? under.item : null) !== (best ? best.item : null)) under = best
        big.icons = list
    }
    function nameOf(i) {
        if (!i || !i.applet) return ""
        const m = i.task ? i.task.model : null
        return m ? m.AppName || m.display || "" : i.applet.plasmoid.title
    }
    // app icons come and go: KDE's list of them says when
    function follow() {
        if (!row && !findRow()) { again.restart(); return }
        const lists = []
        const seek = (item) => { if (/^TaskList/.test(item.toString())) lists.push(item); else for (const c of item.children) seek(c) }
        for (const c of row.children) if (plugin(c) === "org.kde.plasma.icontasks") seek(c)
        for (const l of lists) l.childrenChanged.connect(() => soon.restart())
        soon.restart()
        if (!lists.length && tries++ < 20) again.restart()
    }
    property int tries: 0
    Timer { id: soon; interval: 60; onTriggered: root.collect() }
    Timer { id: again; interval: 300; running: true; onTriggered: root.follow() }
    Timer { id: away; interval: 60; onTriggered: if (root.amount <= 0) big.shut() }

    // KDE's own pop-up with the name would say it twice. Open apps keep theirs: it shows their windows.
    readonly property bool ownName: !!under && !(under.task && !under.task.model.IsLauncher)
    // One for each icon: a single one that moves along never gives the last pop-up back.
    Component {
        id: quiet
        Binding {
            property: "active"
            value: false
            when: root.works && root.amount > 0 && root.ownName && root.under.tip === target
        }
    }

    Item {      // sits on the panel (nothing to see) to know its colours: a window of its own doesn't
        id: colours
        readonly property color ink: Kirigami.Theme.textColor
        readonly property color paper: Kirigami.Theme.backgroundColor
        readonly property color bright: Kirigami.Theme.highlightColor
        readonly property color brightInk: Kirigami.Theme.highlightedTextColor
        readonly property font letters: Kirigami.Theme.defaultFont
    }
    // on the panel's own row: a layer over it would keep the mouse away from the icons, and with it KDE's window previews
    HoverHandler {
        id: watch
        enabled: root.works
        onHoveredChanged: {
            if (!hovered) return
            root.collect()
            root.amount = 1
        }
        onPointChanged: if (hovered) root.mouse = root.upright ? point.scenePosition.y : point.scenePosition.x
    }

    // a window opening (KDE's preview, or ours) looks like the mouse left for a moment: ask the icons before it all shrinks
    Timer {
        interval: 90
        repeat: true
        running: root.amount > 0 && !watch.hovered
        onTriggered: {
            const on = root.icons.find(i => i.tip && i.tip.containsMouse)
            if (!on) root.amount = 0
            else if (on !== root.under && root.amount === 1) {
                const at = on.tip.mapToItem(null, on.tip.width / 2, on.tip.height / 2)
                root.mouse = root.upright ? at.y : at.x
            }
        }
    }

    Window {
        id: big
        readonly property int beyond: root.upright ? 340 : 72          // how far it reaches past the panel: the grown part and the name
        property bool shown: false
        // X11 only lets clicks through if that is asked for while the window is open, and forgets it when it closes.
        // So there it stays open, out of sight, until it is needed.
        property bool through: root.wayland
        Component.onCompleted: if (!root.wayland) { x = -5000; y = -5000; width = 1; height = 1; visible = true }
        function open() {
            shown = true
            if (!root.wayland) { through = false; through = true }
            fits()
            visible = true
        }
        function shut() {
            shown = drawn = false
            icons = []
            if (root.wayland) visible = false
            else x = -5000 - width
        }
        property int side: 0                      // a short panel leaves room for its first and last icon to grow sideways
        property var icons: []
        property bool drawn: false                // only then the icons on the panel hide, so nothing blinks
        flags: Qt.ToolTip | Qt.FramelessWindowHint | (through ? Qt.WindowTransparentForInput : 0) | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
        color: "transparent"
        visible: false
        function fits() {
            const p = root.panel, room = root.upright ? root.Screen.height - p.height : root.Screen.width - p.width
            side = room > 100 ? 40 : 0
            width = p.width + (root.upright ? beyond : 2 * side)
            height = p.height + (root.upright ? 2 * side : beyond)
            x = p.x - (root.upright ? (root.edge === PlasmaCore.Types.RightEdge ? beyond : 0) : side)
            y = p.y - (root.upright ? side : root.edge === PlasmaCore.Types.BottomEdge ? beyond : 0)
            screen = Qt.application.screens.find(s => s.name === root.Screen.name) || screen
            layer.item.place(big, x - root.Screen.virtualX, y - root.Screen.virtualY)
        }
        // where the panel's corner is in this window
        readonly property int left: root.upright ? (root.edge === PlasmaCore.Types.RightEdge ? beyond : 0) : side
        readonly property int top: root.upright ? side : root.edge === PlasmaCore.Types.BottomEdge ? beyond : 0
        onFrameSwapped: if (shown && !drawn) { drawn = true; root.draw() }

        Repeater {
            model: big.icons.length
            Item {
                id: copy
                required property int index
                readonly property var it: big.icons[index] || null
                readonly property real now: it ? it.size + it.more * it.near * root.amount : 0
                width: now
                height: now
                z: it ? it.near : 0
                // it grows away from the edge of the screen
                x: !it ? 0 : !root.upright ? Math.max(0, Math.min(big.width - now, big.left + it.x - now / 2))
                   : big.left + (root.edge === PlasmaCore.Types.LeftEdge ? it.x - it.size / 2 : it.x + it.size / 2 - now)
                y: !it ? 0 : root.upright ? Math.max(0, Math.min(big.height - now, big.top + it.y - now / 2))
                   : big.top + (root.edge === PlasmaCore.Types.TopEdge ? it.y - it.size / 2 : it.y + it.size / 2 - now)
                Kirigami.Icon {
                    width: copy.it ? Math.ceil(copy.it.size) + copy.it.more : 0
                    height: width
                    scale: width > 0 ? copy.now / width : 1
                    transformOrigin: Item.TopLeft
                    roundToIconSize: false
                    animated: false
                    source: copy.it ? copy.it.of.icon.source : ""
                    isMask: copy.it ? copy.it.of.icon.isMask : false
                    Kirigami.Theme.inherit: false
                    Kirigami.Theme.textColor: colours.ink
                }
                Rectangle {      // the number of new messages
                    readonly property var launcher: copy.it && copy.it.of.task ? copy.it.of.task.smartLauncherItem : null
                    visible: !!launcher && launcher.countVisible && launcher.count > 0
                    anchors { right: parent.right; top: parent.top }
                    height: Math.round(copy.now * 0.38)
                    width: Math.max(height, number.implicitWidth + height * 0.5)
                    radius: height / 2
                    color: colours.bright
                    Text {
                        id: number
                        anchors.centerIn: parent
                        text: parent.launcher ? (parent.launcher.count > 99 ? "99+" : parent.launcher.count) : ""
                        color: colours.brightInk
                        font.pixelSize: Math.max(8, parent.height * 0.65)
                    }
                }
            }
        }
        Rectangle {
            id: name
            readonly property string says: root.ownName ? root.nameOf(root.under) : ""
            readonly property var it: big.icons.find(i => root.under && i.of.item === root.under.item) || null
            readonly property real past: it ? it.size / 2 + it.more * it.near * root.amount + 5 : 0      // from the icon's middle to the name
            visible: says !== "" && it !== null
            opacity: root.amount
            x: !it ? 0 : !root.upright ? Math.max(2, Math.min(big.width - width - 2, big.left + it.x - width / 2))
               : root.edge === PlasmaCore.Types.LeftEdge ? big.left + it.x + past : big.left + it.x - past - width
            y: !it ? 0 : root.upright ? big.top + it.y - height / 2
               : root.edge === PlasmaCore.Types.TopEdge ? big.top + it.y + past : big.top + it.y - past - height
            width: Math.min(text.implicitWidth, 260) + 20
            height: 24
            radius: 8
            color: Qt.alpha(colours.paper, 0.94)
            border.width: 1
            border.color: Qt.alpha(colours.ink, 0.16)
            Text {
                id: text
                anchors.centerIn: parent
                width: Math.min(implicitWidth, 260)
                elide: Text.ElideRight
                textFormat: Text.PlainText
                text: name.says
                color: colours.ink
                font: colours.letters
            }
        }
    }
    Component.onDestruction: {
        for (const i of icons) {
            if (i.item) i.item.transform = []
            if (i.quiet) i.quiet.destroy()
        }
        watch.parent = root
        colours.destroy()
    }
}
