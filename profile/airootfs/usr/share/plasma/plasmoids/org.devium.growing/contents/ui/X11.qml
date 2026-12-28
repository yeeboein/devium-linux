// On X11 the window simply goes where it says. Without desktop effects it would be black instead of see-through.
import QtQuick
import org.kde.kwindowsystem

QtObject {
    readonly property bool ready: KX11Extras.compositingActive
    function place(window, x, y) {}
}
