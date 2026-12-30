// The background of your own lock screen: colours or a picture, darker and blurred as you like.
import QtQuick
import QtQuick.Effects

Rectangle {
    id: v
    property var back: ({})
    property string picture: ""        // a file, or "" for only colours
    gradient: Gradient {
        GradientStop { position: 0; color: v.back.top || "#3a5670" }
        GradientStop { position: 1; color: v.back.bottom || "#141a22" }
    }
    Image {
        id: art
        anchors.fill: parent
        source: v.picture ? "file://" + v.picture : ""
        sourceSize: Qt.size(Math.max(1, Math.min(3840, v.width * Screen.devicePixelRatio)), Math.max(1, Math.min(2160, v.height * Screen.devicePixelRatio)))
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
        visible: !!v.picture && !(v.back.blur > 0 && soft.works)
    }
    MultiEffect {
        id: soft
        readonly property bool works: GraphicsInfo.api !== GraphicsInfo.Software      // without a graphics card: just not blurred
        anchors.fill: parent
        source: art
        visible: !!v.picture && works && v.back.blur > 0
        autoPaddingEnabled: false
        blurEnabled: true
        blurMax: 64
        blur: Math.min(1, (v.back.blur || 0) / 100)
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: v.picture ? (v.back.dim || 0) / 100 : 0 }
}
