// A live picture of a window (Wayland)
import QtQuick
import org.kde.pipewire as PipeWire
import org.kde.taskmanager as TaskManager

PipeWire.PipeWireSourceItem {
    property var winId
    nodeId: request.nodeId
    TaskManager.ScreencastingRequest { id: request; uuid: String(winId) }
}
