// Fades the other windows while you look at one (KWin does it)
import QtQuick
import org.kde.plasma.workspace.dbus as DBus

QtObject {
    function show(ids) {
        DBus.SessionBus.asyncCall({service: "org.kde.KWin.HighlightWindow", path: "/org/kde/KWin/HighlightWindow", iface: "org.kde.KWin.HighlightWindow",
                                   member: "highlightWindows", arguments: [ids.map(String)], signature: "(as)"})
    }
}
