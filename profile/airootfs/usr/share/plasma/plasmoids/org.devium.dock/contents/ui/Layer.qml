// On Wayland a window can't say where it wants to be, unless it is a layer like KDE's own panels. This makes it one.
import QtQuick
import org.kde.layershell as LayerShell

QtObject {
    readonly property bool ready: true
    function place(win, left, top) {
        const l = win.LayerShell.Window
        l.scope = "dock"      // what KDE calls its panels: no fading, and window rules (see-through windows) leave it alone
        l.layer = LayerShell.Window.LayerTop
        l.anchors = LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorTop
        l.exclusionZone = -1      // over the panel, not next to it
        l.keyboardInteractivity = LayerShell.Window.KeyboardInteractivityNone
        l.activateOnShow = false
        l.margins.left = left
        l.margins.top = top
    }
}
