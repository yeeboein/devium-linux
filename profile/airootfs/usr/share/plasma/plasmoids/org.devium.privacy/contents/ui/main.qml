// The dock grows a little while an app uses your microphone (orange dot) or camera (green dot).
// devium-privacy-dots finds out who, and puts an empty file per app in the folder this looks at.
import QtQuick
import QtCore
import QtQuick.Layouts
import Qt.labs.folderlistmodel
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    property var mic: []
    property var camera: []
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    property color micColour: "#ff9f0a"
    property color cameraColour: "#30d158"
    property bool still: false            // KDE Lite and Low-RAM mode: nothing moves
    readonly property bool moves: !still && Kirigami.Units.longDuration > 1
    readonly property bool any: mic.length > 0 || camera.length > 0
    readonly property bool both: mic.length > 0 && camera.length > 0
    property real grown: any ? 20 : 0
    Behavior on grown { enabled: root.moves; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }

    // no gap in the dock while nothing is in use
    Plasmoid.status: any || grown > 0 ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    preferredRepresentation: fullRepresentation
    toolTipMainText: both ? "Your microphone and camera are on" : camera.length ? "Your camera is on" : "Your microphone is on"
    toolTipTextFormat: Text.StyledText
    toolTipSubText: {
        const line = (colour, where, what, apps) => "<font color=\"" + colour + "\">●</font> " + where + ": " + apps.map(safe).join(", ") + what
        const out = []
        if (mic.length) out.push(line(micColour, both ? "Top dot" : "This dot", " can hear you", mic))
        if (camera.length) out.push(line(cameraColour, both ? "Bottom dot" : "This dot", " can see you", camera))
        return out.join("<br>")
    }
    function safe(text) { return text.replace(/&/g, "&amp;").replace(/</g, "&lt;") }

    FolderListModel {
        id: files
        folder: StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/devium-privacy"
        showDirs: false
        nameFilters: ["mic *", "camera *", "colour *", "still"]
        onCountChanged: root.read()
        onStatusChanged: root.read()
    }
    // the folder may be made a moment after the taskbar starts: look again a few times
    Timer {
        property int tries: 0
        interval: 8000
        running: tries < 4
        repeat: true
        onTriggered: {
            tries++
            const f = files.folder
            files.folder = ""
            files.folder = f
        }
    }
    function read() {
        if (files.status !== FolderListModel.Ready) return
        const m = [], c = []
        let calm = false
        for (let i = 0; i < files.count; i++) {
            const f = files.get(i, "fileName")
            if (f.startsWith("mic ")) m.push(f.slice(4))
            else if (f.startsWith("camera ")) c.push(f.slice(7))
            else if (f.startsWith("colour mic ")) micColour = "#" + f.slice(11)
            else if (f.startsWith("colour camera ")) cameraColour = "#" + f.slice(14)
            else if (f === "still") calm = true
        }
        still = calm
        mic = m
        camera = c
    }

    fullRepresentation: PlasmaCore.ToolTipArea {      // KDE shows no tip by itself for a widget that is all on the panel
        active: root.any
        mainText: root.toolTipMainText
        subText: root.toolTipSubText
        textFormat: Text.StyledText
        Layout.minimumWidth: root.vertical ? 0 : root.grown
        Layout.preferredWidth: Layout.minimumWidth
        Layout.maximumWidth: root.vertical ? Infinity : root.grown
        Layout.minimumHeight: root.vertical ? root.grown : 0
        Layout.preferredHeight: Layout.minimumHeight
        Layout.maximumHeight: root.vertical ? root.grown : Infinity
        // one above the other, like a colon; one alone sits in the middle
        component Dot: Rectangle {
            property bool on
            property real place: 0
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height / 2 - height / 2 + place
            width: 8
            height: 8
            radius: 4
            scale: on ? 1 : 0
            opacity: on ? 1 : 0
            visible: opacity > 0
            Behavior on scale { enabled: root.moves; NumberAnimation { duration: 380; easing.type: Easing.OutBack; easing.overshoot: 2.2 } }
            Behavior on opacity { enabled: root.moves; NumberAnimation { duration: 220 } }
            Behavior on place { enabled: root.moves; NumberAnimation { duration: 320; easing.type: Easing.InOutCubic } }
            Behavior on color { enabled: root.moves; ColorAnimation { duration: 300 } }
        }
        Dot { on: root.mic.length > 0; color: root.micColour; place: root.camera.length ? -7 : 0 }
        Dot { on: root.camera.length > 0; color: root.cameraColour; place: root.mic.length ? 7 : 0 }
    }
}
