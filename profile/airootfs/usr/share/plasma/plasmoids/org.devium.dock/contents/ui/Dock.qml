// The icons of the dock: where they are, how they grow, and the mouse.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

Item {
    id: dock
    required property var root
    required property var tasks
    readonly property var o: root.o
    readonly property bool upright: root.upright
    readonly property int edge: root.edge
    readonly property bool wayland: Qt.platform.pluginName.startsWith("wayland")
    readonly property bool moves: Kirigami.Units.longDuration > 1      // "Animations: off" in KDE's settings counts here too

    // ---------------------------------------------------------------- sizes
    readonly property int count: apps.count
    readonly property int rows: root.onDesktop ? 1 : o.rows
    readonly property int long: Math.ceil(count / rows)                // how many next to each other
    readonly property real thick: (root.onDesktop ? Math.min(height, 96) : upright ? width : height) / rows
    readonly property int gap: 4 + 3 * o.spacing
    readonly property int full: Math.max(12, Math.round(thick) - (rows > 1 ? 4 : 8))
    readonly property int icon: long > 0 ? Math.max(12, Math.min(full, Math.floor((upright ? height : width) / long) - gap)) : full
    readonly property int step: icon + gap
    readonly property int want: Math.max(1, long) * (full + gap)
    readonly property int least: Math.max(1, long) * (Math.min(full, 16) + gap)
    Layout.minimumWidth: upright ? 0 : least
    Layout.preferredWidth: upright ? -1 : want
    Layout.maximumWidth: upright || root.onDesktop ? Infinity : want
    Layout.minimumHeight: !upright ? 0 : least
    Layout.preferredHeight: !upright ? (root.onDesktop ? 56 : -1) : want
    Layout.maximumHeight: !upright || root.onDesktop ? Infinity : want
    readonly property real start: Math.max(0, ((upright ? height : width) - long * step) / 2)

    // ---------------------------------------------------------------- colours
    readonly property color ink: Kirigami.Theme.textColor
    readonly property color paper: Kirigami.Theme.backgroundColor
    readonly property color bright: Kirigami.Theme.highlightColor
    readonly property color brightInk: Kirigami.Theme.highlightedTextColor
    readonly property font letters: Kirigami.Theme.defaultFont
    function inkOn(c) { c = Qt.color(c); return c.r * 0.3 + c.g * 0.59 + c.b * 0.11 > 0.6 ? "#16191e" : "#ffffff" }

    // ---------------------------------------------------------------- things only some systems have
    Loader { id: sound; active: dock.o.speaker; source: "Sound.qml" }
    property var backend: null
    property var counterOf: null
    Component.onCompleted: {
        for (const from of ["plasma.applet.org.kde.plasma.taskmanager", "org.kde.plasma.private.taskmanager"]) {
            const a = Qt.createComponent(from, "SmartLauncherItem"), b = Qt.createComponent(from, "Backend")
            if (!backend && b.status === Component.Ready) backend = b.createObject(dock)
            if (!counterOf && a.status === Component.Ready) counterOf = a
        }
        findFriends()
    }

    // ---------------------------------------------------------------- the icons
    Repeater {
        id: apps
        model: dock.tasks
        delegate: Item {
            id: cell
            required property var model
            required property int index
            readonly property string says: dock.root.tidy(String(model.AppName || model.display || ""))
            readonly property var picture: model.decoration
            readonly property bool open: !!model.IsWindow || !!model.IsGroupParent
            readonly property bool active: !!model.IsActive
            readonly property bool wants: !!model.IsDemandingAttention || (counter ? !!counter.urgent : false)
            readonly property int number: counter && counter.countVisible ? counter.count : 0
            readonly property real part: counter && counter.progressVisible ? counter.progress / 100 : -1
            readonly property bool loud: sound.item !== null && open && sound.item.apps.length >= 0 && sound.item.hears(model.AppPid, model.AppName, model.AppId)
            property QtObject counter: dock.counterOf ? dock.counterOf.createObject(cell) : null
            onCounterChanged: if (counter) counter.launcherUrl = Qt.binding(() => cell.model.LauncherUrlWithoutIcon)
            readonly property int place: Math.floor(index / dock.rows)
            readonly property int row: index % dock.rows
            width: dock.upright ? dock.thick : dock.step
            height: dock.upright ? dock.step : dock.thick
            x: dock.upright ? row * dock.thick : dock.start + place * dock.step
            y: dock.upright ? dock.start + place * dock.step : row * dock.thick + (dock.root.onDesktop ? dock.height - dock.thick : 0)
            z: dock.dragging === index ? 2 : 1
            Behavior on x { enabled: dock.moves && dock.dragging >= 0; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
            Behavior on y { enabled: dock.moves && dock.dragging >= 0; NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

            Rectangle {      // light while you point at it, and when it wants you
                anchors.centerIn: parent
                width: dock.icon + 6
                height: width
                radius: width * 0.24
                color: cell.wants ? "#f0a050" : dock.o.marks === "glow" && cell.active ? (dock.o.mark_colour || dock.ink) : dock.ink
                readonly property real rest: cell.wants ? 0.35 : dock.o.marks === "glow" && cell.open ? (cell.active ? 0.26 : 0.1) : 0
                opacity: dock.pointed === cell && !dock.works ? Math.max(rest, dock.o.hover / 100) : rest
                Behavior on opacity { NumberAnimation { duration: 120 } }
            }
            Face { id: flat; anchors.centerIn: parent; dock: apps.parent; of: cell; size: dock.icon; now: dock.icon; opacity: big.lifted && dock.works ? 0 : dock.dragging === cell.index ? 0.6 : 1 }
            Rectangle {      // open apps have a dot, the one in front a longer one
                readonly property bool line: dock.o.marks === "line"
                readonly property real thin: Math.min(3.5 * Math.max(dock.o.mark_size / 100, 0.6), 7)
                readonly property real wide: Math.min(dock.icon, (line ? dock.icon * (cell.active ? 0.72 : 0.4) : cell.active ? 14 : 5) * dock.o.mark_size / 100)
                visible: cell.open && (line || dock.o.marks === "dot")
                width: dock.upright ? thin : Math.max(thin, wide)
                height: dock.upright ? Math.max(thin, wide) : thin
                Behavior on width { enabled: dock.moves; NumberAnimation { duration: 150 } }
                Behavior on height { enabled: dock.moves; NumberAnimation { duration: 150 } }
                radius: thin / 2
                color: cell.wants ? "#f0a050" : dock.o.mark_colour || dock.ink
                opacity: cell.active ? 1 : cell.model.IsMinimized ? 0.35 : 0.75
                x: !dock.upright ? (parent.width - width) / 2 : dock.edge === PlasmaCore.Types.LeftEdge ? 0 : parent.width - width
                y: dock.upright ? (parent.height - height) / 2 : dock.edge === PlasmaCore.Types.TopEdge ? 0 : parent.height - height
            }
            // the big one, in the window over the panel (on the desktop: right here)
            Face {
                id: grown
                parent: dock.stage
                dock: apps.parent
                of: cell
                visible: dock.works && big.shown && size > 0
            }
            readonly property alias face: grown
            readonly property alias flat: flat
        }
        onItemRemoved: Qt.callLater(dock.draw)
        onItemAdded: { Qt.callLater(dock.draw); publish.restart() }
    }
    Timer {      // where windows go when you minimise them
        id: publish
        interval: 300
        onTriggered: { for (let i = 0; i < apps.count; i++) {
            const c = apps.itemAt(i)
            if (!c || !c.open) continue
            const me = dock.root.at(i)
            const p = c.mapToGlobal(0, 0)
            try { dock.tasks.requestPublishDelegateGeometry(me, Qt.rect(p.x, p.y, c.width, c.height), c) } catch (e) {
                try { dock.tasks.requestPublishDelegateGeometry(me, c) } catch (again) {}      // the newest Plasma works out the place itself
            }
        } }
    }
    onWidthChanged: publish.restart()
    onHeightChanged: publish.restart()
    onCountChanged: publish.restart()

    // ---------------------------------------------------------------- the start button, the trash and your picture grow along
    readonly property var friendly: ["org.kde.plasma.kickoff", "org.kde.plasma.kicker", "org.kde.plasma.kickerdash", "org.kde.plasma.trash", "org.kde.plasma.icon",
                                     "org.devium.dockpic", "org.kde.plasma.showdesktop"]
    property Item panelRow: null
    property var friends: []      // [{box, icon, face, tip}]
    function plugin(child) { const a = child.applet; return a && a.plasmoid ? a.plasmoid.pluginName : "" }
    function findFriends() {
        if (root.onDesktop) return
        let up = root
        while (up && !(up.parent && Array.from(up.parent.children).filter(c => plugin(c) !== "").length > 1)) up = up.parent
        if (up && panelRow !== up.parent) { panelRow = up.parent; watch.parent = panelRow }
        const found = []
        for (const c of panelRow ? panelRow.children : []) {
            if (friendly.indexOf(plugin(c)) < 0 || !c.visible) continue
            const old = friends.find(f => f.box === c)
            if (old && alive(old.icon) && old.icon.visible) { found.push(old); continue }
            let icon = null, tip = null
            const seek = i => {      // not the hidden ones: the start button has three, for each kind of picture
                if (!i.visible) return
                if (!tip && i.mainText !== undefined && i.subText !== undefined && i.active !== undefined) tip = i
                if (!icon && i.width >= 16 && i.source !== undefined && /^(Icon|Image|AnimatedImage|QQuickImage|QQuickAnimatedImage)(_|\()/.test(i.toString())) icon = i
                for (const k of i.children) seek(k)
            }
            seek(c)
            if (!icon) continue
            const face = friendFace.createObject(stage, {dock: dock})
            face.icon = icon
            face.says = c.applet.plasmoid.title
            found.push({box: c, icon: icon, face: face, tip: tip, quiet: tip ? quiet.createObject(dock, {target: tip}) : null})
        }
        for (const f of friends) if (found.indexOf(f) < 0) { if (alive(f.box)) f.box.opacity = 1; f.face.destroy(); if (f.quiet) f.quiet.destroy() }
        friends = found
    }
    Connections { target: dock.panelRow; function onChildrenChanged() { Qt.callLater(dock.findFriends) } }
    function alive(thing) { try { return !!thing && thing.width !== undefined } catch (e) { return false } }
    Component {
        id: friendFace
        Face {
            property Item icon: null
            property string says: ""
            of: this
            readonly property var picture: icon ? icon.source : ""
            readonly property bool mask: icon ? !!icon.isMask : false
            readonly property int number: 0
            readonly property real part: -1
            readonly property bool loud: false
            readonly property var model: null
            visible: dock !== null && dock.works && big.shown && size > 0
        }
    }
    Component {      // KDE's own pop-up would say the name twice
        id: quiet
        Binding { property: "active"; value: false; when: dock.works && dock.amount > 0 && dock.o.names }
    }

    // ---------------------------------------------------------------- growing
    readonly property bool works: o.on && !root.editing && dragging < 0 && !busy && count + friends.length > 0 && (root.onDesktop || (layer.status === Loader.Ready && layer.item.ready))
    property bool busy: false                 // a menu is open
    property real mouse: -1
    property real amount: 0                   // 0: at rest, 1: fully grown; in between while the mouse comes and goes
    property var under: null                  // the big one under the mouse
    property var pointed: null                // the app under the mouse, growing or not
    Behavior on amount { enabled: dock.moves && dock.o.speed > 0; NumberAnimation { duration: dock.o.speed; easing.type: Easing.OutQuad } }
    onAmountChanged: draw()
    onMouseChanged: draw()
    onWorksChanged: if (works) big.prepare(); else rest()
    Loader { id: layer; source: dock.wayland ? "Layer.qml" : "X11.qml" }

    function more(size) { return Math.round(Math.min(size * o.grow_size / 100, o.grow_most)) }
    // how much of that for an icon this far from the mouse. 0: under it, 1: too far away
    function share(far) {
        if (far >= 1) return 0
        if (o.curve === "pointy") return Math.pow(1 - far, 1.5)
        if (o.curve === "flat") return Math.min(1, (1 - far) * 5)
        return Math.pow(Math.cos(far * Math.PI / 2), 2)
    }
    function rest() {
        amount = 0
        under = null
        lifted(false)
        big.shut()
    }
    function lifted(on) { big.lifted = on; for (const f of friends) if (alive(f.box)) f.box.opacity = on ? 0 : 1 }
    function draw() {
        if (!works || amount <= 0) {
            if (amount <= 0) { under = null; lifted(false); away.restart() }
            return
        }
        if (!big.shown) big.open()
        away.stop()
        const all = [], full = root.onDesktop ? dock : null
        for (let i = 0; i < apps.count; i++) {
            const c = apps.itemAt(i)
            if (c) all.push({at: c.mapToItem(full, c.width / 2, c.height / 2), size: icon, deep: icon, long: icon, face: c.face, row: c.row})
        }
        for (const f of friends) if (alive(f.box) && alive(f.icon)) {
            // a picture of your own can have any shape. long: along the panel, deep: from the edge of the screen
            const w = f.icon.paintedWidth || Math.min(f.icon.width, f.icon.height), h = f.icon.paintedHeight || w
            all.push({at: f.icon.mapToItem(null, f.icon.width / 2, f.icon.height / 2), size: Math.max(w, h, 1), deep: Math.max(1, upright ? w : h), long: upright ? h : w, face: f.face, row: -1})
        }
        const near = all.map(e => {
            const along = upright ? e.at.y : e.at.x, off = Math.abs(along - mouse), extra = Math.round(more(e.deep) * e.size / e.deep)
            const n = share(Math.max(0, off - Math.max(0, e.long - e.deep) / 2) / (e.deep * Math.max(0.7, o.reach + 0.2)))
            return {face: e.face, row: e.row, along: along, across: upright ? e.at.x : e.at.y, size: e.size, deep: e.deep, slim: e.long / e.size, more: extra, near: n,
                    past: off - e.long / 2, now: e.size + extra * n * amount, push: 0}
        })
        let best = null
        for (const e of near) if (e.past < e.deep * 0.6 && (!best || e.past < best.past)) best = e
        // Big icons push the others aside. The spot under the mouse never moves, so you always click the one you see.
        const short = (a, b) => !o.push ? 0 : Math.max(0, (a.now * a.slim + b.now * b.slim) / 2 + o.big_gap * amount - (b.along - a.along)) * Math.min(1, amount)
        for (let r = 0; r < rows; r++) {
            const list = near.filter(e => e.row === r || e.row === -1).sort((a, b) => a.along - b.along)
            let right = list.findIndex(e => e.along > mouse)
            if (right < 0) right = list.length
            if (right > 0 && right < list.length) {
                const a = list[right - 1], b = list[right], part = (mouse - a.along) / Math.max(1, b.along - a.along), d = short(a, b)
                a.push = -d * part
                b.push = d * (1 - part)
            }
            for (let n = right - 2; n >= 0; n--) list[n].push = list[n + 1].push - short(list[n], list[n + 1])
            for (let n = right + 1; n < list.length; n++) list[n].push = list[n - 1].push + short(list[n - 1], list[n])
        }
        for (const e of near) {
            const f = e.face
            f.size = e.size
            f.flat = e.deep / e.size
            f.more = e.more
            f.now = e.now
            f.near = e.near
            f.along = e.along + e.push
            f.across = e.across
            f.up = best && e.face === best.face ? o.lift * amount : 0
            f.faded = !best || e.face === best.face ? 0 : o.dim / 100 * amount
        }
        const face = best ? best.face : null
        if (under !== face) {
            under = face
            if (face && o.hop && moves) face.jump()
        }
    }
    Timer { id: away; interval: 60; onTriggered: if (dock.amount <= 0) big.shut() }
    Timer {      // while you're there: apps open and close, and the panel gets longer or moves
        interval: 33
        repeat: true
        running: dock.amount > 0
        onTriggered: { big.follow(); dock.draw() }
    }

    // ---------------------------------------------------------------- the mouse
    HoverHandler {      // on the panel's own row, so the start button counts too, and nothing gets between it and the mouse
        id: watch
        parent: dock
        enabled: !dock.root.editing
        onHoveredChanged: {
            if (hovered) { gone.stop(); dock.findFriends(); if (dock.works) dock.amount = 1 }
            else gone.restart()
        }
        onPointChanged: if (hovered) {
            const p = dock.root.onDesktop ? dock.mapFromItem(null, point.scenePosition) : point.scenePosition
            dock.mouse = dock.upright ? p.y : p.x
            const mine = dock.mapFromItem(null, point.scenePosition)
            dock.pointed = dock.find(mine.x, mine.y)
            if (dock.works && dock.amount === 0) dock.amount = 1
        }
    }
    Timer { id: gone; interval: 70; onTriggered: { dock.amount = 0; dock.pointed = null } }
    onPointedChanged: {
        if (o.highlight) lightTimer.restart()
        if (pointed && pointed.open && o.previews && !root.editing && !busy) look.restart()
        else { look.stop(); if (preview.of && pointed && pointed !== preview.of) preview.shut() }
        if (!pointed) preview.leaving()
    }
    Timer { id: look; interval: preview.visible ? 60 : 550; onTriggered: if (dock.pointed && dock.pointed.open && dock.dragging < 0 && !dock.busy) preview.show(dock.pointed) }
    Timer { id: lightTimer; interval: 250; onTriggered: dock.highlight(dock.pointed && dock.pointed.open ? dock.pointed.model.WinIdList : []) }
    function highlight(ids) { lights.item && lights.item.show(ids || []) }
    Loader { id: lights; active: dock.o.highlight; source: "Highlight.qml" }

    function find(x, y) {      // the app here, or null
        const l = Math.floor(((upright ? y : x) - start) / step), r = Math.min(rows - 1, Math.max(0, Math.floor((upright ? x : y - (root.onDesktop ? height - thick : 0)) / thick)))
        const n = l * rows + r
        return l >= 0 && n >= 0 && n < apps.count ? apps.itemAt(n) : null
    }
    property int dragging: -1
    MouseArea {
        id: clicks
        anchors.fill: parent
        z: 5
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        property var from: null
        property bool outside: false
        preventStealing: true
        onPressed: mouse => {
            const c = dock.find(mouse.x, mouse.y)
            if (!c) { mouse.accepted = false; return }      // the panel's own menu
            preview.shut()
            from = {x: mouse.x, y: mouse.y, cell: c}
            if (mouse.button === Qt.RightButton) { dock.menu(c); from = null }
        }
        onPositionChanged: mouse => {
            if (!from || !(pressedButtons & Qt.LeftButton)) return
            const c = dock.dragging
            if (c < 0 && Math.hypot(mouse.x - from.x, mouse.y - from.y) > 12) { dock.dragging = from.cell.index; dock.amount = 0 }
            if (dock.dragging < 0) return
            const far = dock.upright ? Math.max(-mouse.x, mouse.x - dock.width) : Math.max(-mouse.y, mouse.y - dock.height)
            outside = far > dock.thick * 1.2
            const to = dock.find(Math.max(1, Math.min(dock.width - 1, mouse.x)), Math.max(1, Math.min(dock.height - 1, mouse.y)))
            if (!outside && dock.o.sort === "1" && to && to.index !== dock.dragging) { const n = to.index; if (dock.tasks.move(dock.dragging, n)) dock.dragging = n }
        }
        onReleased: mouse => {
            const was = dock.dragging, f = from
            from = null
            dock.dragging = -1
            if (was >= 0) {
                dock.tasks.syncLaunchers()
                if (outside) {      // dragged off the dock: gone from it, like on a Mac
                    const url = dock.tasks.data(dock.root.at(was), dock.root.atm.LauncherUrlWithoutIcon)
                    if (dock.tasks.launcherPosition(url) >= 0) dock.tasks.requestRemoveLauncher(url)
                }
                outside = false
                return
            }
            const c = dock.find(mouse.x, mouse.y)
            if (!f || !c || c !== f.cell) return
            if (mouse.button === Qt.MiddleButton) dock.root.middle(c.index)
            else dock.root.click(c.index, !!(mouse.modifiers & Qt.ShiftModifier))
        }
        onCanceled: { from = null; dock.dragging = -1; outside = false }
        property int turned: 0
        onWheel: wheel => {
            if (!dock.o.wheel) { wheel.accepted = false; return }
            turned += wheel.angleDelta.y || wheel.angleDelta.x
            if (Math.abs(turned) >= 120) { dock.root.turn(turned > 0 ? -1 : 1); turned = 0 }
        }
    }
    DropArea {      // an app from the menu is kept here, a file opens with the app you drop it on
        anchors.fill: parent
        property var over: null
        onPositionChanged: drag => { const c = dock.find(drag.x, drag.y); if (c !== over) { over = c; spring.restart() } }
        onExited: { over = null; spring.stop() }
        onDropped: drop => {
            const urls = Array.from(drop.urls || []), app = u => /\.desktop$|^applications:|^preferred:/.test(String(u)), c = dock.find(drop.x, drop.y)
            urls.filter(app).forEach(u => dock.tasks.requestAddLauncher(u))
            const files = urls.filter(u => !app(u))
            if (files.length && c) dock.tasks.requestOpenUrls(dock.root.at(c.index), files)
            over = null
            spring.stop()
            if (urls.length) drop.accept(Qt.CopyAction)
        }
        Timer { id: spring; interval: 600; onTriggered: if (parent.over && parent.over.open) dock.tasks.requestActivate(dock.root.at(parent.over.index)) }
    }
    Component { id: menus; Menu {} }
    function menu(cell) {
        const m = menus.createObject(dock, {root: root, tasks: tasks, me: tasks.makePersistentModelIndex ? tasks.makePersistentModelIndex(cell.index) : root.at(cell.index), backend: backend, visualParent: cell})
        if (!m) return
        busy = true
        m.Component.destruction.connect(() => dock.busy = false)
        m.show()
    }

    // ---------------------------------------------------------------- the big icons
    readonly property Item stage: root.onDesktop ? here : big.contentItem
    Item { id: here; anchors.fill: parent; z: 4 }

    // As long as the edge of the screen, so it never has to change when the panel does. On Wayland it is always there with
    // nothing in it: opening it each time would be late, and KDE would fade it in and out.
    Window {
        id: big
        transientParent: null      // Plasma never hides a panel that still has a window of its own open
        readonly property var panel: dock.Window.window
        readonly property int beyond: 7 + dock.o.grow_most + dock.o.lift + (dock.o.hop ? 9 : 0) + dock.o.name_away + (dock.upright ? name.widest + 20 : name.height)
        property bool shown: false
        property bool lifted: false               // the big ones are really on the screen, so the small ones can go
        property int frames: 0
        property int left: 0                      // where the panel's corner is in this window
        property int top: 0
        property int panelX: 0
        property int panelY: 0
        // X11 only lets clicks through if that is asked for while the window is open, and forgets it when it closes.
        // So there it stays open, out of sight, until it is needed.
        property bool through: dock.wayland
        flags: Qt.ToolTip | Qt.FramelessWindowHint | (through ? Qt.WindowTransparentForInput : 0) | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
        color: "transparent"
        visible: false
        Component.onCompleted: if (!dock.wayland && !dock.root.onDesktop) { x = -5000; y = -5000; width = 1; height = 1; visible = true }
        function prepare() {
            if (dock.root.onDesktop || !dock.wayland || !dock.works || !panel || visible) return
            fits()
            visible = true
        }
        function open() {
            shown = true
            if (dock.root.onDesktop) { dock.lifted(true); return }
            if (!dock.wayland) { through = false; through = true }
            fits()
            visible = true
            frames = 0
            requestUpdate()
        }
        function shut() {
            shown = false
            if (lifted) dock.lifted(false)
            if (!dock.wayland && !dock.root.onDesktop) x = -5000 - width
        }
        function fits() {
            const p = panel, s = dock.Screen, there = Qt.application.screens.find(a => a.name === s.name)
            if (!p) return
            if (there && screen !== there && screen.name !== s.name) {
                if (dock.wayland) visible = false      // it can only pick a screen while it is closed
                screen = there
            }
            width = dock.upright ? p.width + beyond : s.width
            height = dock.upright ? s.height : p.height + beyond
            const atX = !dock.upright ? s.virtualX : p.x - (dock.edge === PlasmaCore.Types.RightEdge ? beyond : 0)
            const atY = dock.upright ? s.virtualY : p.y - (dock.edge === PlasmaCore.Types.BottomEdge ? beyond : 0)
            x = atX
            y = atY
            panelX = p.x
            panelY = p.y
            left = p.x - atX
            top = p.y - atY
            layer.item.place(big, atX - s.virtualX, atY - s.virtualY)
        }
        function follow() {
            if (!panel || dock.root.onDesktop) return
            const dx = panel.x - panelX, dy = panel.y - panelY
            if (dx === 0 && dy === 0) return
            dock.mouse -= dock.upright ? dy : dx      // the panel moved, the mouse didn't
            fits()
        }
        onFrameSwapped: if (shown && !lifted && dock.amount > 0) { if (++frames >= 3) dock.lifted(true); else requestUpdate() }
    }
    readonly property alias big: big

    Rectangle {      // the light behind the one under the mouse
        parent: dock.stage
        readonly property var it: dock.under
        visible: big.shown && dock.works && dock.o.spot !== "none" && it !== null
        z: -1
        width: it ? it.width * 1.16 : 0
        height: width
        x: it ? it.x - (width - it.width) / 2 : 0
        y: it ? it.y - (height - it.height) / 2 : 0
        radius: dock.o.spot === "circle" ? width / 2 : width * 0.24
        opacity: dock.amount * dock.o.spot_see / 100
        color: dock.o.spot_colour || dock.bright
    }
    Rectangle {
        id: name
        parent: dock.stage
        readonly property int widest: Math.max(260, dock.o.name_size * 18)
        readonly property var it: dock.under
        readonly property string says: it && it.of ? it.of.says : ""
        readonly property real past: it ? (it.now - it.size / 2) * it.flat + it.off + dock.o.name_away : 0      // from the icon's middle to the name
        visible: dock.o.names && dock.works && big.shown && says !== "" && !preview.visible
        z: 9
        opacity: dock.amount
        x: !it ? 0 : !dock.upright ? (dock.root.onDesktop ? big.left + it.along - width / 2 : Math.max(2, Math.min(big.width - width - 2, big.left + it.along - width / 2)))
           : dock.edge === PlasmaCore.Types.LeftEdge ? big.left + it.across + past : big.left + it.across - past - width
        y: !it ? 0 : dock.upright ? big.top + it.along - height / 2
           : dock.edge === PlasmaCore.Types.TopEdge ? big.top + it.across + past : big.top + it.across - past - height
        width: Math.min(text.implicitWidth, widest) + 20
        height: dock.o.name_size + 11
        radius: Math.min(dock.o.name_round, height / 2)
        color: Qt.alpha(dock.o.name_fill || dock.paper, dock.o.name_see / 100)
        border.width: dock.o.name_line ? 1 : 0
        border.color: Qt.alpha(dock.ink, 0.16)
        Text {
            id: text
            anchors.centerIn: parent
            width: Math.min(implicitWidth, name.widest)
            elide: Text.ElideRight
            textFormat: Text.PlainText
            text: name.says
            color: dock.o.name_ink || (dock.o.name_fill ? dock.inkOn(dock.o.name_fill) : dock.ink)
            font.family: dock.letters.family
            font.pixelSize: dock.o.name_size
            font.bold: dock.o.name_bold
        }
    }

    // ---------------------------------------------------------------- small pictures of the open windows
    Preview { id: preview; dock: apps.parent; placer: layer.item }
    readonly property alias preview: preview
    Component.onDestruction: { for (const f of friends) if (alive(f.box)) f.box.opacity = 1 }
}
