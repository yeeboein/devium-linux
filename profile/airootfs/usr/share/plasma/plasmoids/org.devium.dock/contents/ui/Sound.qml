// Which apps make a sound right now
import QtQuick
import org.kde.plasma.private.volume

Item {
    id: sound
    property var apps: []      // [{pid, name, id}]
    function hears(pid, name, id) { return apps.some(a => a.pid && a.pid === pid || a.id && a.id === id || a.name && a.name === String(name).toLowerCase()) }
    function look() {
        const out = []
        for (let i = 0; i < list.count; i++) { const s = list.objectAt(i); if (s && s.on) out.push({pid: s.pid, name: s.name, id: s.app}) }
        apps = out
    }
    Instantiator {
        id: list
        model: PulseObjectFilterModel {
            filters: [{role: "VirtualStream", value: false}]
            sourceModel: SinkInputModel {}
        }
        delegate: QtObject {
            required property var model
            readonly property var about: model.Client ? model.Client.properties : ({})
            readonly property bool on: !model.Corked && !model.Muted
            readonly property int pid: Number(about["application.process.id"]) || 0
            readonly property string name: String(about["application.name"] || "").toLowerCase()
            readonly property string app: about["pipewire.access.portal.app_id"] || ""
            onOnChanged: Qt.callLater(sound.look)
        }
        onObjectAdded: Qt.callLater(sound.look)
        onObjectRemoved: Qt.callLater(sound.look)
    }
}
