// Paints KDE's own password box the way you designed it. It stays KDE's: this only finds it in the lock screen and changes its place
// and colours. If a new version of KDE looks different inside, that part is left as KDE made it, so you can always unlock.
import QtQuick
import QtQuick.Layouts

QtObject {
    id: v
    property Item screen           // everything on the lock screen
    property var item: ({})
    property real u: 1
    property var tries: 0
    property var log: []

    function has(i, name) { try { return i[name] !== undefined } catch (e) { return false } }
    function find(i, test, deep) {
        if (!i || deep > 14) return null
        if (test(i)) return i
        for (const c of i.children || []) { const f = find(c, test, deep + 1); if (f) return f }
        return null
    }
    function step(name, act) { try { act(); log.push(name) } catch (e) { console.warn("Devium lock screen: " + name + ": " + e) } }

    property Timer look: Timer {      // KDE's part comes a moment after the picture
        interval: 60; repeat: true; triggeredOnStart: true
        running: v.item.look === "own" && v.tries < 80
        onTriggered: if (v.paint()) v.tries = 1000; else v.tries++
    }
    property Component paper: Component { Rectangle { property var o; property real u: 1; radius: Math.min(width, height) * o.round / 100; color: Qt.alpha(o.colour, 1 - o.see / 100)
                                                      border { width: o.line * u; color: o.line_colour } } }

    function paint() {
        const main = find(screen, i => has(i, "mainPasswordBox") && has(i, "lockScreenUiVisible"), 0)
        const box = main ? main.mainPasswordBox : null
        if (!box || box.width < 10 || !box.parent || !box.parent.parent) return false
        const o = item, row = box.parent, column = row.parent, top = find(screen, i => has(i, "uiVisible") && has(i, "blockUI"), 0)
        step("size", () => {
            const wide = o.width * u
            column.Layout.maximumWidth = wide
            column.Layout.preferredWidth = wide
            column.Layout.minimumWidth = wide
            row.Layout.preferredWidth = wide
            box.Layout.preferredHeight = o.height * u
            box.Layout.fillWidth = true
        })
        step("paper", () => { box.background = paper.createObject(box, {o: o, u: u}) })
        step("letters", () => {
            box.color = o.ink
            box.placeholderTextColor = Qt.alpha(o.ink, 0.6)
            box.placeholderText = o.text
            box.font.family = o.font
            box.font.pixelSize = Math.max(8, o.height * 0.42 * u)
            box.horizontalAlignment = o.align === "center" ? TextInput.AlignHCenter : TextInput.AlignLeft
            box.leftPadding = box.rightPadding = 18 * u
        })
        if (!o.eye) step("eye", () => { box.rightActions = [] })
        for (const c of row.children) if (c !== box && has(c, "clicked")) step("arrow", () => { c.visible = o.arrow })
        if (!o.person) step("person", () => { main.userList.opacity = 0; main.userList.enabled = false })
        step("buttons", () => { for (const b of main.actionItems) if (!o.buttons) b.visible = false })
        const fader = find(top, i => has(i, "mainStack") && has(i, "footer") && has(i, "clock"), 0)
        if (fader && !o.bottom) step("bottom", () => { fader.footer.visible = false })
        if (fader && !o.soft) step("soft", () => { fader.visible = false })
        step("solid", () => { row.opacity = o.opacity / 100 })
        move.at = {box: box, stack: fader ? fader.mainStack : main.parent}
        move.restart()
        return true
    }
    property Timer move: Timer {      // once everything has its size: where the box is, and where you want it
        property var at: null
        property int left: 6
        interval: 50; repeat: true
        onTriggered: v.step("place", () => {
            const b = at.box, p = b.mapToItem(v.screen, b.width / 2, b.height / 2), dx = v.item.x * v.screen.width - p.x, dy = v.item.y * v.screen.height - p.y
            if (Math.abs(dx) > 1 || Math.abs(dy) > 1) {
                at.stack.anchors.leftMargin += dx
                at.stack.anchors.rightMargin -= dx
                at.stack.y += dy
            }
            if (--left <= 0) { stop(); console.info("Devium lock screen: box at " + Math.round(b.mapToItem(v.screen, 0, 0).x) + "," + Math.round(b.mapToItem(v.screen, 0, 0).y) + " size " + Math.round(b.width) + "x" + Math.round(b.height) + " done " + v.log.join(" ")) }
        })
    }
}
