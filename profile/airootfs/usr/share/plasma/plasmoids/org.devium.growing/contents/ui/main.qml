// Growing icons: the icons on a panel grow under your mouse, like on a Mac, with the name next to them. Works on every
// panel, on every side of the screen. The panel itself stays exactly as it is: the big icons are drawn in a see-through
// window over it that lets every click through, and there is none of it while you edit the panel. How they grow is picked
// in Devium Tools > Dock (usr/lib/devium/dock_options.py), which writes it here as one piece of text.
import QtQuick
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root
    Plasmoid.status: PlasmaCore.Types.HiddenStatus
    readonly property bool editing: !!(Plasmoid.containment && Plasmoid.containment.corona && Plasmoid.containment.corona.editMode)
    readonly property var o: {
        const normal = {on: true, grow_size: 40, grow_most: 36, reach: 2, speed: 130, curve: "soft", push: true, big_gap: 3, lift: 0, hop: false, dim: 0,
                        spot: "none", spot_colour: "", spot_see: 30, names: true, name_size: 13, name_bold: false, name_ink: "", name_fill: "", name_see: 94,
                        name_round: 8, name_away: 5, name_line: true, badge: true, badge_size: 38, badge_colour: ""}
        try { return Object.assign(normal, JSON.parse(Plasmoid.configuration.options)) } catch (e) { return normal }
    }
    readonly property int edge: Plasmoid.location
    readonly property bool upright: edge === PlasmaCore.Types.LeftEdge || edge === PlasmaCore.Types.RightEdge
    readonly property bool wayland: Qt.platform.pluginName.startsWith("wayland")
    readonly property bool works: o.on && !editing && layer.status === Loader.Ready && layer.item.ready && (upright || edge === PlasmaCore.Types.TopEdge || edge === PlasmaCore.Types.BottomEdge)
    readonly property var growing: ["org.kde.plasma.kickoff", "org.kde.plasma.kicker", "org.kde.plasma.kickerdash", "org.kde.plasma.icontasks",
                                    "org.kde.plasma.trash", "org.kde.plasma.icon", "org.kde.plasma.quicklaunch", "org.kde.plasma.showdesktop"]
    readonly property var panel: root.Window.window
    property Item row: null                   // the layout that holds every widget of the panel
    property var icons: []                    // [{icon, item, hide, copy, quiet, task, applet, tip}], in the order they are on the panel
    property var under: null                  // the one under the mouse
    property real mouse: -1
    property real amount: 0                   // 0: at rest, 1: fully grown; in between while the mouse comes and goes
    Behavior on amount { enabled: Kirigami.Units.longDuration > 1 && root.o.speed > 0; NumberAnimation { duration: root.o.speed; easing.type: Easing.OutQuad } }
    onAmountChanged: draw()
    onMouseChanged: draw()
    onWorksChanged: if (works) big.prepare(); else { rest(); big.visible = !wayland }

    Plasmoid.contextualActions: [PlasmaCore.Action { text: i18n("Customise the dock…"); icon.name: "configure"; onTriggered: opener.connectSource("devium-tools dock") }]
    Plasma5Support.DataSource { id: opener; engine: "executable"; onNewData: source => disconnectSource(source) }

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
        // the start button shows a picture that isn't square as an Image
        if ((/^Icon(_|\()/.test(item.toString()) || (!task && /^(Image|QQuickImage)(_|\()/.test(item.toString()))) && item.width >= 16 && item.source !== undefined) {
            out.push({icon: item, item: /Loader/.test(item.parent.toString()) ? item.parent : item, applet: applet, task: task, tip: tip})
            return
        }
        for (const c of item.children) look(c, out, applet, task, tip)
    }
    function collect() {
        if (!row && !findRow()) return
        const found = []
        for (const c of row.children) if (growing.indexOf(plugin(c)) >= 0 && c.visible) look(c, found, c.applet, null, null)
        for (const i of icons) if (!found.some(f => f.item === i.item)) { show(i); if (i.quiet) i.quiet.destroy(); i.copy.leave() }
        for (const f of found) {
            const old = icons.find(i => i.item === f.item)
            f.hide = old ? old.hide : hider.createObject(f.item)
            f.copy = old ? old.copy : grown.createObject(big.contentItem)
            f.app = !!f.task
            f.copy.picture = f.icon.source
            f.copy.mask = !!f.icon.isMask
            f.copy.task = f.task
            if (!old) {      // its picture is ready before you come
                f.copy.size = Math.min(f.icon.width, f.icon.height)
                f.copy.more = moreOf(f.copy.size)
                f.copy.now = f.copy.size
            }
            f.quiet = old && old.tip === f.tip ? old.quiet : f.tip ? quiet.createObject(root, {target: f.tip}) : null
            if (old && old.quiet && old.quiet !== f.quiet) old.quiet.destroy()
            if (!old) {
                f.item.transform = [f.hide]
                const tip = f.tip
                if (tip && tip.toolTipVisibleChanged) tip.toolTipVisibleChanged.connect(on => root.popped(tip, on))
            }
        }
        icons = found
        big.prepare()
        draw()
    }
    function moreOf(size) { return Math.round(Math.min(size * o.grow_size / 100, o.grow_most)) }
    // how much of that for an icon this far from the mouse. 0: under it, 1: too far away
    function share(far) {
        if (far >= 1) return 0
        if (o.curve === "pointy") return Math.pow(1 - far, 1.5)
        if (o.curve === "flat") return Math.min(1, (1 - far) * 5)
        return Math.pow(Math.cos(far * Math.PI / 2), 2)
    }
    // KDE takes icons away at any time; asking a gone one anything is an error
    function alive(thing) { try { return !!thing && thing.width !== undefined } catch (e) { return false } }
    function show(i) { if (alive(i.item) && i.hide) i.hide.xScale = 1 }
    function rest() {
        for (const i of icons) show(i)
        amount = 0
        under = null
        big.shut()
    }
    // Where an icon is on the panel, also while it is hidden there. Added up by hand: nothing can be mapped through
    // something with no width.
    function placeOf(i) {
        let x = i.icon.width / 2, y = i.icon.height / 2, n = i.icon
        while (n && n !== i.item) { x += n.x; y += n.y; n = n.parent }
        return i.item.parent.mapToItem(null, i.item.x + x, i.item.y + y)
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
            if (!alive(i.item) || !alive(i.icon)) { fresh = Math.max(fresh, 1); continue }      // its copy stays until collect() has the new one
            if (!i.hide || !i.item.visible || !i.item.parent) { i.copy.size = 0; continue }
            // a picture of your own can have any shape. long: along the panel, deep: from the edge of the screen
            const w = i.icon.paintedWidth || Math.min(i.icon.width, i.icon.height), h = i.icon.paintedHeight || w
            const size = Math.max(w, h, 1), deep = Math.max(1, upright ? w : h), long = upright ? h : w
            const at = placeOf(i), along = upright ? at.y : at.x, off = Math.abs(along - mouse), past = off - long / 2
            const far = Math.max(0, off - Math.max(0, long - deep) / 2) / (deep * Math.max(0.7, o.reach + 0.2))
            if (past < nearest && past < deep * 0.6) { best = i; nearest = past }
            const more = Math.round(moreOf(deep) * size / deep)
            const thick = upright ? panel.width : panel.height, across = upright ? at.x : at.y
            const fromEdge = edge === PlasmaCore.Types.BottomEdge || edge === PlasmaCore.Types.RightEdge ? across : thick - across
            const fits = Math.max(0, Math.min(more, (fromEdge - deep / 2 - 3) * size / deep))      // how much bigger it can be inside the panel
            const near = share(far)
            list.push({of: i, along: along, across: across, size: size, flat: deep / size, slim: long / size, more: more, near: near,
                       now: size + (more + (fits - more) * below) * near * amount, push: 0})
        }
        // Big icons push the others aside. The spot under the mouse never moves, so you always click the one you see.
        list.sort((a, b) => a.along - b.along)
        const short = (a, b) => !o.push ? 0 : Math.max(0, (a.now * a.slim + b.now * b.slim) / 2 + o.big_gap * amount - (b.along - a.along)) * Math.min(1, amount)
        let right = list.findIndex(e => e.along > mouse)
        if (right < 0) right = list.length
        if (right > 0 && right < list.length) {
            const a = list[right - 1], b = list[right], part = (mouse - a.along) / Math.max(1, b.along - a.along), d = short(a, b)
            a.push = -d * part
            b.push = d * (1 - part)
        }
        for (let n = right - 2; n >= 0; n--) list[n].push = list[n + 1].push - short(list[n], list[n + 1])
        for (let n = right + 1; n < list.length; n++) list[n].push = list[n - 1].push + short(list[n - 1], list[n])
        for (const e of list) {
            const c = e.of.copy
            c.picture = e.of.icon.source
            c.mask = !!e.of.icon.isMask
            c.says = nameOf(e.of)
            c.more = e.more
            c.size = e.size
            c.flat = e.flat
            c.now = e.now
            c.near = e.near
            c.along = e.along + e.push
            c.across = e.across
            c.up = e.of === best ? o.lift * amount * (1 - below) : 0
            c.faded = e.of === best || !best ? 0 : o.dim / 100 * amount
            e.of.hide.xScale = c.seen >= 3 ? 0 : 1      // only once the big one is really on the screen, so nothing blinks
        }
        if (!best && fresh > 0 && under && alive(under.copy)) return      // the app you clicked is getting its new icon
        if (under !== best) {
            under = best
            if (best && o.hop && Kirigami.Units.longDuration > 1) best.copy.jump()
        }
    }
    function inkOn(c) { c = Qt.color(c); return c.r * 0.3 + c.g * 0.59 + c.b * 0.11 > 0.6 ? "#16191e" : "#ffffff" }
    function nameOf(i) {
        if (!i || !i.applet) return ""
        if (i.app && !alive(i.task)) return i.copy ? i.copy.says : ""
        const m = i.app ? i.task.model : null
        return m ? m.AppName || m.display || "" : i.applet.plasmoid.title
    }
    // app icons come and go: KDE's list of them says when
    function follow() {
        if (!row && !findRow()) { again.restart(); return }
        const lists = []
        const seek = (item) => { if (/^TaskList/.test(item.toString())) lists.push(item); else for (const c of item.children) seek(c) }
        for (const c of row.children) if (plugin(c) === "org.kde.plasma.icontasks") seek(c)
        for (const l of lists) l.childrenChanged.connect(() => { fresh = 8; soon.restart() })
        soon.restart()
        if (!lists.length && tries++ < 20) again.restart()
    }
    property int tries: 0
    property int fresh: 0      // KDE gives an app that starts a new icon: look again a few times, or the big one is gone for a moment
    Timer { id: soon; interval: 60; onTriggered: root.collect() }
    Timer { id: again; interval: 300; running: true; onTriggered: root.follow() }
    Timer { id: away; interval: 60; onTriggered: if (root.amount <= 0) big.shut() }

    // KDE's own pop-up with the name would say it twice. Open apps keep theirs: it shows their windows (one that is still
    // starting has none yet).
    readonly property bool ownName: !!under && o.names && !(root.alive(under.task) && under.task.model && (under.task.model.IsWindow || under.task.model.IsGroupParent))
    // That pop-up sits right on the panel, so the icon grows only as far as the panel goes while it is there.
    property var popup: null
    property real below: popup && under && popup === under.tip && !ownName ? 1 : 0
    Behavior on below { enabled: Kirigami.Units.longDuration > 1; NumberAnimation { duration: 130; easing.type: Easing.OutQuad } }
    onBelowChanged: draw()
    function popped(tip, on) { if (on) popup = tip; else if (popup === tip) popup = null }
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

    // while you're there: apps open and close, and the panel gets longer or moves
    Timer {
        interval: 33
        repeat: true
        running: root.amount > 0
        onTriggered: {
            big.follow()
            if (root.fresh > 0) { root.fresh--; root.collect() } else root.draw()
        }
    }

    Component {      // one for each icon, and it stays with that icon: nothing is loaded again while the mouse moves
        id: grown
        Item {
            id: copy
            property var picture: ""
            property bool mask: false
            property string says: ""
            property var task: null
            property real size: 0      // the longest side
            property real flat: 1      // how high it is (from the edge of the screen), as a part of that
            property real now: 0
            property real more: 0
            property real near: 0
            property real along: 0
            property real across: 0
            property real up: 0        // lifted off the panel
            property real hop: 0
            property real faded: 0
            readonly property real off: up + hop
            function jump() { hopping.restart() }
            SequentialAnimation {
                id: hopping
                NumberAnimation { target: copy; property: "hop"; to: 9; duration: 110; easing.type: Easing.OutQuad }
                NumberAnimation { target: copy; property: "hop"; to: 0; duration: 260; easing.type: Easing.OutBounce }
            }
            property int seen: 0       // how many times it was drawn
            // its icon is gone from the panel. An app that starts gets a new one in a moment: until then this one stays
            function leave() {
                if (!big.shown || near <= 0) { destroy(); return }
                task = null
                near = -1
                bye.start()
            }
            Timer { id: bye; interval: 330; onTriggered: copy.destroy() }
            visible: size > 0
            opacity: big.shown ? 1 - faded : 0
            width: now
            height: now
            z: near
            // it grows away from the edge of the screen
            x: !root.upright ? big.left + along - now / 2 : big.left + (root.edge === PlasmaCore.Types.LeftEdge ? across - size * flat / 2 - now * (1 - flat) / 2 + off : across + size * flat / 2 - now * (1 + flat) / 2 - off)
            y: root.upright ? big.top + along - now / 2 : big.top + (root.edge === PlasmaCore.Types.TopEdge ? across - size * flat / 2 - now * (1 - flat) / 2 + off : across + size * flat / 2 - now * (1 + flat) / 2 - off)
            Kirigami.Icon {
                width: Math.ceil(copy.size) + copy.more
                height: width
                scale: width > 0 ? copy.now / width : 1
                transformOrigin: Item.TopLeft
                roundToIconSize: false
                animated: false
                source: copy.picture
                isMask: copy.mask
                Kirigami.Theme.inherit: false
                Kirigami.Theme.textColor: colours.ink
            }
            Rectangle {      // the number of new messages
                readonly property var launcher: copy.task ? copy.task.smartLauncherItem : null
                visible: root.o.badge && !!launcher && launcher.countVisible && launcher.count > 0
                anchors { right: parent.right; top: parent.top }
                height: Math.round(copy.now * root.o.badge_size / 100)
                width: Math.max(height, number.implicitWidth + height * 0.5)
                radius: height / 2
                color: root.o.badge_colour || colours.bright
                Text {
                    id: number
                    anchors.centerIn: parent
                    text: parent.launcher ? (parent.launcher.count > 99 ? "99+" : parent.launcher.count) : ""
                    color: root.o.badge_colour ? root.inkOn(root.o.badge_colour) : colours.brightInk
                    font.pixelSize: Math.max(8, parent.height * 0.65)
                }
            }
        }
    }

    // As long as the edge of the screen, so it never has to change when the panel does. On Wayland it is always there with
    // nothing in it: opening it each time would be late, and KDE would fade it in and out.
    Window {
        id: big
        transientParent: null      // Plasma never hides a panel that still has a window of its own open
        readonly property int beyond: 7 + root.o.grow_most + root.o.lift + (root.o.hop ? 9 : 0) + root.o.name_away + (root.upright ? name.widest + 20 : name.height)          // how far it reaches past the panel: the grown part and the name
        property bool shown: false
        property int left: 0                      // where the panel's corner is in this window
        property int top: 0
        property int panelX: 0                    // where the panel was; on Wayland this window doesn't know its own place
        property int panelY: 0
        // X11 only lets clicks through if that is asked for while the window is open, and forgets it when it closes.
        // So there it stays open, out of sight, until it is needed.
        property bool through: root.wayland
        flags: Qt.ToolTip | Qt.FramelessWindowHint | (through ? Qt.WindowTransparentForInput : 0) | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
        color: "transparent"
        visible: false
        Component.onCompleted: if (!root.wayland) { x = -5000; y = -5000; width = 1; height = 1; visible = true }
        function prepare() {
            if (!root.wayland || !root.works || !root.panel || visible) return
            fits()
            visible = true
        }
        function open() {
            shown = true
            if (!root.wayland) { through = false; through = true }
            fits()
            visible = true
        }
        function shut() {
            shown = false
            for (const i of root.icons) i.copy.seen = 0
            if (!root.wayland) x = -5000 - width
        }
        function fits() {
            const p = root.panel, s = root.Screen, there = Qt.application.screens.find(a => a.name === s.name)
            if (there && screen !== there && screen.name !== s.name) {
                if (root.wayland) visible = false      // it can only pick a screen while it is closed
                screen = there
            }
            width = root.upright ? p.width + beyond : s.width
            height = root.upright ? s.height : p.height + beyond
            const atX = root.upright ? p.x - (root.edge === PlasmaCore.Types.RightEdge ? beyond : 0) : s.virtualX
            const atY = root.upright ? s.virtualY : p.y - (root.edge === PlasmaCore.Types.BottomEdge ? beyond : 0)
            x = atX
            y = atY
            panelX = p.x
            panelY = p.y
            left = p.x - atX
            top = p.y - atY
            layer.item.place(big, atX - s.virtualX, atY - s.virtualY)
        }
        function follow() {
            const dx = root.panel.x - panelX, dy = root.panel.y - panelY
            if (dx === 0 && dy === 0) return
            root.mouse -= root.upright ? dy : dx      // the panel moved, the mouse didn't
            fits()
        }
        onFrameSwapped: {
            const waiting = shown ? root.icons.filter(i => i.copy.seen < 3) : []
            if (!waiting.length) return
            for (const i of waiting) i.copy.seen++
            root.draw()
            requestUpdate()
        }

        Rectangle {      // the light behind the one under the mouse
            readonly property var it: root.under ? root.under.copy : null
            visible: big.shown && root.o.spot !== "none" && it !== null && root.alive(it)
            z: -1
            width: visible ? it.width * 1.16 : 0
            height: width
            x: visible ? it.x - (width - it.width) / 2 : 0
            y: visible ? it.y - (height - it.height) / 2 : 0
            radius: root.o.spot === "circle" ? width / 2 : width * 0.24
            opacity: root.amount * root.o.spot_see / 100
            color: root.o.spot_colour || colours.bright
        }
        Rectangle {
            id: name
            readonly property int widest: Math.max(260, root.o.name_size * 18)
            readonly property string says: root.ownName ? root.nameOf(root.under) : ""
            readonly property var it: root.under ? root.under.copy : null
            readonly property real past: it ? (it.now - it.size / 2) * it.flat + it.off + root.o.name_away : 0      // from the icon's middle to the name
            visible: root.o.names && big.shown && says !== "" && it !== null
            z: 9
            opacity: root.amount
            x: !it ? 0 : !root.upright ? Math.max(2, Math.min(big.width - width - 2, big.left + it.along - width / 2))
               : root.edge === PlasmaCore.Types.LeftEdge ? big.left + it.across + past : big.left + it.across - past - width
            y: !it ? 0 : root.upright ? big.top + it.along - height / 2
               : root.edge === PlasmaCore.Types.TopEdge ? big.top + it.across + past : big.top + it.across - past - height
            width: Math.min(text.implicitWidth, widest) + 20
            height: root.o.name_size + 11
            radius: Math.min(root.o.name_round, height / 2)
            color: Qt.alpha(root.o.name_fill || colours.paper, root.o.name_see / 100)
            border.width: root.o.name_line ? 1 : 0
            border.color: Qt.alpha(colours.ink, 0.16)
            Text {
                id: text
                anchors.centerIn: parent
                width: Math.min(implicitWidth, name.widest)
                elide: Text.ElideRight
                textFormat: Text.PlainText
                text: name.says
                color: root.o.name_ink || (root.o.name_fill ? root.inkOn(root.o.name_fill) : colours.ink)
                font.family: colours.letters.family
                font.pixelSize: root.o.name_size
                font.bold: root.o.name_bold
            }
        }
    }
    Component.onDestruction: {
        for (const i of icons) {
            if (i.item) i.item.transform = []
            if (i.quiet) i.quiet.destroy()
            if (i.copy) i.copy.destroy()
        }
        watch.enabled = false
        colours.destroy()
    }
}
