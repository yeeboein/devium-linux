// The Devium dock: one widget that is the whole list of apps. It works on every panel, on every side of the screen, and on the
// desktop. It keeps its own list of apps (KDE's TasksModel, the same one KDE's taskbar uses) and draws its own icons, so nothing
// of KDE is changed, hidden or copied. What can be changed about it is in Devium Tools > Dock (usr/lib/devium/dock_options.py),
// which writes it here as one piece of text.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: widget
    readonly property var o: {
        const normal = {on: true, grow_size: 40, grow_most: 36, reach: 2, speed: 130, curve: "soft", push: true, big_gap: 3, lift: 0, hop: false, dim: 0,
                        spot: "none", spot_colour: "", spot_see: 30, names: true, name_size: 13, name_bold: false, name_ink: "", name_fill: "", name_see: 94,
                        name_round: 8, name_away: 5, name_line: true, badge: true, badge_size: 38, badge_colour: "", spacing: 2, rows: 1, marks: "dot", mark_size: 100,
                        mark_colour: "", hover: 12, previews: true, highlight: false, group: true, sort: "1", here: true, screen: false, minimised: false,
                        click_hides: true, middle: "2", wheel: false, attention: true, speaker: true, starting: "bounce"}
        try { return Object.assign(normal, JSON.parse(Plasmoid.configuration.options)) } catch (e) { return normal }
    }
    readonly property bool editing: !!(Plasmoid.containment && Plasmoid.containment.corona && Plasmoid.containment.corona.editMode)
    readonly property bool onDesktop: Plasmoid.formFactor === PlasmaCore.Types.Planar
    readonly property int edge: onDesktop ? PlasmaCore.Types.BottomEdge : Plasmoid.location
    readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property var atm: TaskManager.AbstractTasksModel

    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.DefaultBackground | PlasmaCore.Types.ConfigurableBackground
    Plasmoid.status: o.attention && tasks.anyTaskDemandsAttention ? PlasmaCore.Types.NeedsAttentionStatus : PlasmaCore.Types.PassiveStatus
    Plasmoid.contextualActions: [PlasmaCore.Action { text: i18n("Customise the dock…"); icon.name: "configure"; onTriggered: widget.customise() }]
    function customise() { opener.connectSource("devium-tools dock") }
    Plasma5Support.DataSource { id: opener; engine: "executable"; onNewData: source => disconnectSource(source) }

    // Super + 1 to 9: KDE asks the widget on the panel for it
    function activateTaskAtIndex(n) { if (typeof n === "number" && n < tasks.count) click(n) }

    property TaskManager.TasksModel tasks: TaskManager.TasksModel {
        id: tasks
        screenGeometry: Plasmoid.containment ? Plasmoid.containment.screenGeometry : Qt.rect(0, 0, 0, 0)
        activity: activityInfo.currentActivity
        filterByScreen: widget.o.screen
        filterByActivity: true
        filterNotMinimized: widget.o.minimised
        hideActivatedLaunchers: true
        separateLaunchers: true
        launchInPlace: widget.o.sort === "1"
        groupInline: false
        groupingWindowTasksThreshold: -1
        groupMode: widget.o.group ? TaskManager.TasksModel.GroupApplications : TaskManager.TasksModel.GroupDisabled
        sortMode: ({"0": TaskManager.TasksModel.SortDisabled, "1": TaskManager.TasksModel.SortManual, "2": TaskManager.TasksModel.SortAlpha,
                    "5": TaskManager.TasksModel.SortLastActivated})[widget.o.sort] ?? TaskManager.TasksModel.SortManual
        property bool ready: false
        onLauncherListChanged: if (ready) Plasmoid.configuration.launchers = launcherList
        Component.onCompleted: {
            launcherList = Plasmoid.configuration.launchers
            ready = true
            // the newest Plasma follows the workspace by itself, older ones have to be told
            if ("filterByCurrentVirtualDesktop" in tasks) tasks.filterByCurrentVirtualDesktop = Qt.binding(() => widget.o.here)
            else {
                tasks.virtualDesktop = Qt.binding(() => desktops.currentDesktop)
                tasks.filterByVirtualDesktop = Qt.binding(() => widget.o.here)
            }
        }
    }
    Connections {      // Devium Tools changed the pinned apps
        target: Plasmoid.configuration
        function onLaunchersChanged() {
            if (String(tasks.launcherList) !== String(Plasmoid.configuration.launchers)) tasks.launcherList = Plasmoid.configuration.launchers
        }
    }
    TaskManager.VirtualDesktopInfo { id: desktops }
    property alias desktops: desktops
    TaskManager.ActivityInfo { id: activityInfo }

    // ---------------------------------------------------------------- what a click does
    function at(row, child) { return child === undefined ? tasks.makeModelIndex(row) : tasks.makeModelIndex(row, child) }
    function ask(index, role) { return tasks.data(index, role) }
    function windows(row) {      // the windows of the app in this place
        const me = at(row)
        if (!ask(me, atm.IsGroupParent)) return ask(me, atm.IsWindow) ? [me] : []
        const out = []
        for (let c = 0; c < tasks.rowCount(me); c++) out.push(at(row, c))
        return out
    }
    function click(row, fresh) {
        const me = at(row), all = windows(row)
        if (fresh || !all.length) { if (fresh && all.length) tasks.requestNewInstance(me); else tasks.requestActivate(me); return }
        if (all.length === 1) {
            if (ask(all[0], atm.IsActive) && o.click_hides) tasks.requestToggleMinimized(all[0])
            else tasks.requestActivate(all[0])
            return
        }
        const now = all.findIndex(w => ask(w, atm.IsActive))
        if (now >= 0) { tasks.requestActivate(all[(now + 1) % all.length]); return }
        const last = w => { const t = ask(w, atm.LastActivated); return t ? t.getTime() : 0 }
        tasks.requestActivate(all.reduce((a, b) => last(b) > last(a) ? b : a))
    }
    function middle(row) {
        const me = at(row)
        if (o.middle === "1") tasks.requestClose(me)
        else if (o.middle === "2") tasks.requestNewInstance(me)
        else if (o.middle === "3") tasks.requestToggleMinimized(me)
    }
    function turn(by) {      // the wheel: the next or previous window, over all apps
        const all = []
        for (let r = 0; r < tasks.count; r++) all.push(...windows(r))
        if (!all.length) return
        const now = all.findIndex(w => ask(w, atm.IsActive))
        tasks.requestActivate(all[(now + by + all.length) % all.length])
    }
    function tidy(name) {      // an app that isn't installed has only its file's name
        if (!/^[\w-]+(\.[\w-]+)+$/.test(name)) return name
        const last = name.replace(/\.desktop$/, "").split(".").pop()
        return last.charAt(0).toUpperCase() + last.slice(1)
    }

    fullRepresentation: Dock { root: widget; tasks: widget.tasks }
}
