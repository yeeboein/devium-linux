// The dock grows a little while an app uses your microphone (orange dot) or camera (green dot).
// devium-privacy-dots finds out who, and puts an empty file per app in the folder this looks at.
import QtQuick
import QtCore
import QtQuick.Layouts
import Qt.labs.folderlistmodel
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore

PlasmoidItem {
    id: root
    property var mic: []
    property var camera: []
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property int dots: (mic.length ? 1 : 0) + (camera.length ? 1 : 0)
    property real grown: dots * 14 + (dots ? 8 : 0)
    Behavior on grown { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

    // no gap in the dock while nothing is in use
    Plasmoid.status: dots || grown > 0 ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    preferredRepresentation: fullRepresentation
    toolTipMainText: mic.length && camera.length ? "Microphone and camera in use" : camera.length ? "Camera in use" : "Microphone in use"
    toolTipSubText: (mic.length ? "Microphone: " + mic.join(", ") : "") + (mic.length && camera.length ? "\n" : "")
                    + (camera.length ? "Camera: " + camera.join(", ") : "")

    FolderListModel {
        id: files
        folder: StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/devium-privacy"
        showDirs: false
        nameFilters: ["mic *", "camera *"]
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
        for (let i = 0; i < files.count; i++) {
            const f = files.get(i, "fileName")
            if (f.startsWith("mic ")) m.push(f.slice(4))
            else c.push(f.slice(7))
        }
        mic = m
        camera = c
    }

    fullRepresentation: Item {
        Layout.minimumWidth: root.vertical ? 0 : root.grown
        Layout.preferredWidth: Layout.minimumWidth
        Layout.maximumWidth: root.vertical ? Infinity : root.grown
        Layout.minimumHeight: root.vertical ? root.grown : 0
        Layout.preferredHeight: Layout.minimumHeight
        Layout.maximumHeight: root.vertical ? root.grown : Infinity
        clip: true
        Grid {
            anchors.centerIn: parent
            columns: root.vertical ? 1 : 2
            spacing: 6
            Repeater {
                model: [{on: root.mic.length > 0, colour: "#ff9f0a"}, {on: root.camera.length > 0, colour: "#30d158"}]
                Rectangle {
                    required property var modelData
                    visible: modelData.on
                    width: 8
                    height: 8
                    radius: 4
                    color: modelData.colour
                }
            }
        }
    }
}
