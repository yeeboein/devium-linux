// What you get with a right click on an app in the dock
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras

PlasmaExtras.Menu {
    id: menu
    property var root
    property var tasks
    property var me                 // which app
    property var backend: null      // KDE's list of things an app can do ("New private window"), when it is there
    readonly property var atm: root.atm
    placement: root.edge === PlasmaCore.Types.LeftEdge ? PlasmaExtras.Menu.RightPosedTopAlignedPopup : root.edge === PlasmaCore.Types.RightEdge ? PlasmaExtras.Menu.LeftPosedTopAlignedPopup
             : root.edge === PlasmaCore.Types.TopEdge ? PlasmaExtras.Menu.BottomPosedLeftAlignedPopup : PlasmaExtras.Menu.TopPosedLeftAlignedPopup
    onStatusChanged: if (status === PlasmaExtras.Menu.Closed) Qt.callLater(menu.destroy)

    property Component entry: Component { PlasmaExtras.MenuItem {} }
    property Component sub: Component { PlasmaExtras.Menu {} }
    function add(to, text, icon, act, more) {
        const i = entry.createObject(to, Object.assign({text: text, icon: icon}, more || {}))
        if (act) i.clicked.connect(act)
        to.addMenuItem(i)
        return i
    }
    function line() { menu.addMenuItem(entry.createObject(menu, {separator: true})) }
    function show() {
        const get = role => tasks.data(me, role), url = get(atm.LauncherUrlWithoutIcon), launcher = get(atm.IsLauncher), row = me.row
        let actions = []
        try { actions = backend ? backend.jumpListActions(url, menu) : [] } catch (e) {}
        for (const a of actions) if (typeof a !== "string") menu.addMenuItem(entry.createObject(menu, {action: a}))
        if (actions.length) line()
        const all = root.windows(row)
        if (all.length > 1) {
            all.slice(0, 15).forEach(w => add(menu, String(tasks.data(w, 0) || "").slice(0, 60), "window", () => tasks.requestActivate(w)))
            line()
        }
        if (launcher) add(menu, i18n("Open"), "document-open", () => tasks.requestActivate(me))
        else if (get(atm.CanLaunchNewInstance) !== false) add(menu, i18n("New window"), "window-new", () => tasks.requestNewInstance(me))
        const pinned = tasks.launcherPosition(url) >= 0
        if (String(url) !== "") add(menu, pinned ? i18n("Take it off the dock") : i18n("Keep it on the dock"), pinned ? "window-unpin" : "window-pin",
                                    () => pinned ? tasks.requestRemoveLauncher(url) : tasks.requestAddLauncher(url))
        if (!launcher && all.length) {
            line()
            const ids = root.desktops.desktopIds, names = root.desktops.desktopNames
            if (ids.length > 1 && get(atm.IsVirtualDesktopsChangeable)) {
                const item = add(menu, i18n("Move to workspace"), "virtual-desktops"), list = sub.createObject(menu, {visualParent: item.action})
                add(list, i18n("All workspaces"), "", () => all.forEach(w => tasks.requestVirtualDesktops(w, [])))
                ids.forEach((id, n) => add(list, names[n], "", () => all.forEach(w => tasks.requestVirtualDesktops(w, [id]))))
            }
            if (all.length === 1) {
                add(menu, get(atm.IsMinimized) ? i18n("Bring back") : i18n("Minimise"), "window-minimize", () => tasks.requestToggleMinimized(me))
                add(menu, get(atm.IsMaximized) ? i18n("Normal size") : i18n("Maximise"), "window-maximize", () => tasks.requestToggleMaximized(me))
                add(menu, i18n("Always on top"), "window-keep-above", () => tasks.requestToggleKeepAbove(me), {checkable: true, checked: !!get(atm.IsKeepAbove)})
            }
            add(menu, all.length > 1 ? i18n("Close all windows") : i18n("Close"), "window-close", () => tasks.requestClose(me))
        }
        line()
        add(menu, i18n("Customise the dock…"), "configure", () => root.customise())
        const edit = Plasmoid.containment ? Plasmoid.containment.internalAction("configure") : null
        if (edit) menu.addMenuItem(entry.createObject(menu, {action: edit}))
        openRelative()
    }
}
