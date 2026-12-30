// Small live pictures of an app's windows, in a window of their own right past the big icon. Click one to go there.
import QtQuick
import QtQuick.Window
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

Window {
    id: preview
    property var dock
    property var placer      // Layer.qml or X11.qml
    property var of: null
    property var list: []      // [{index, title, id, small}]
    readonly property bool upright: dock.upright
    readonly property int each: list.length > 5 ? 150 : 210
    readonly property int most: Math.floor((dock.Screen.width - 60) / (each + 8))
    readonly property int columns: upright ? 1 : Math.max(1, Math.min(list.length, most))
    flags: Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint
    color: "transparent"
    visible: false
    width: columns * (each + 8) + 8
    height: Math.min(Math.ceil(list.length / columns) * (each * 0.62 + 34) + 8, dock.Screen.height - 120)

    function read() {
        const t = dock.tasks, r = dock.root, a = r.atm
        list = r.windows(of.index).map(w => ({index: w, title: String(t.data(w, 0) || ""), id: (t.data(w, a.WinIdList) || [])[0], small: !!t.data(w, a.IsMinimized)}))
    }
    function show(cell) {
        if (!placer && !dock.root.onDesktop) return
        of = cell
        read()
        if (!list.length) { shut(); return }
        const s = dock.Screen, at = cell.mapToGlobal(cell.width / 2, cell.height / 2), panel = dock.Window.window
        const reach = (dock.o.on ? dock.more(dock.icon) + dock.o.lift : 0) + 10
        const p = {x: panel.x, y: panel.y, w: panel.width, h: panel.height}
        if (dock.root.onDesktop) { const q = dock.mapToGlobal(0, 0); p.x = q.x; p.y = q.y; p.w = dock.width; p.h = dock.height }
        let left = at.x - width / 2, top = p.y - reach - height
        if (dock.edge === PlasmaCore.Types.TopEdge) top = p.y + p.h + reach
        else if (upright) { top = at.y - height / 2; left = dock.edge === PlasmaCore.Types.LeftEdge ? p.x + p.w + reach : p.x - reach - width }
        left = Math.max(s.virtualX + 6, Math.min(s.virtualX + s.width - width - 6, left))
        top = Math.max(s.virtualY + 6, Math.min(s.virtualY + s.height - height - 6, top))
        const there = Qt.application.screens.find(a => a.name === s.name)
        if (there && screen.name !== s.name) { visible = false; screen = there }
        x = left
        y = top
        if (placer) placer.place(preview, left - s.virtualX, top - s.virtualY)
        visible = true
    }
    function shut() { bye.stop(); visible = false; of = null; list = [] }
    function leaving() { if (visible) bye.restart() }
    Timer { id: bye; interval: 380; onTriggered: if (!inside.hovered && !dock.pointed) preview.shut() }
    Timer { id: again; interval: 250; onTriggered: if (preview.of) { preview.read(); if (!preview.list.length) preview.shut() } }
    Connections { target: preview.of; ignoreUnknownSignals: true; function onOpenChanged() { again.restart() } }
    onOfChanged: if (!of) visible = false

    Rectangle {
        anchors.fill: parent
        radius: 14
        color: Qt.alpha(preview.dock.paper, 0.96)
        border.width: 1
        border.color: Qt.alpha(preview.dock.ink, 0.16)
        HoverHandler { id: inside; onHoveredChanged: if (!hovered) bye.restart() }
        Flickable {
            anchors { fill: parent; margins: 4 }
            contentHeight: grid.height
            clip: true
            Grid {
                id: grid
                columns: preview.columns
                Repeater {
                    model: preview.list
                    delegate: Item {
                        id: one
                        required property var modelData
                        width: preview.each + 8
                        height: preview.each * 0.62 + 34
                        Rectangle { anchors { fill: parent; margins: 2 } radius: 10; color: preview.dock.ink; opacity: point.hovered ? 0.12 : 0 }
                        HoverHandler { id: point }
                        function close() { preview.dock.tasks.requestClose(one.modelData.index); again.restart() }
                        MouseArea {
                            anchors.fill: parent
                            acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                            onClicked: mouse => {
                                if (mouse.button === Qt.MiddleButton) { one.close(); return }
                                preview.dock.tasks.requestActivate(one.modelData.index)
                                preview.shut()
                            }
                        }
                        Text {
                            x: 10; y: 6
                            width: parent.width - 40
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                            text: one.modelData.title
                            color: preview.dock.ink
                            font.family: preview.dock.letters.family
                            font.pixelSize: 12
                        }
                        Rectangle {
                            anchors { right: parent.right; top: parent.top; margins: 5 }
                            width: 20; height: 20; radius: 10
                            color: shutIt.hovered ? "#e5484d" : Qt.alpha(preview.dock.ink, 0.12)
                            Text { anchors.centerIn: parent; text: "✕"; font.pixelSize: 10; color: shutIt.hovered ? "#ffffff" : preview.dock.ink }
                            HoverHandler { id: shutIt }
                            MouseArea { anchors.fill: parent; onClicked: one.close() }
                        }
                        Item {
                            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; top: parent.top; leftMargin: 8; rightMargin: 8; topMargin: 27; bottomMargin: 7 }
                            Loader {
                                id: live
                                anchors.fill: parent
                                active: !one.modelData.small && one.modelData.id !== undefined
                                Component.onCompleted: if (active) setSource(preview.dock.wayland ? "Thumb.qml" : "ThumbX11.qml", {winId: one.modelData.id})
                            }
                            Kirigami.Icon {      // a minimised window has no picture
                                anchors.centerIn: parent
                                width: 48; height: 48
                                visible: live.status !== Loader.Ready || live.item.ready === false
                                source: preview.of ? preview.of.picture : ""
                            }
                        }
                    }
                }
            }
        }
    }
}
