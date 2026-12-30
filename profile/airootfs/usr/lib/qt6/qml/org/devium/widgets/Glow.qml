// Light around something, in its own colour. Without a graphics card there is none, and the thing itself is shown as it is.
import QtQuick
import QtQuick.Effects

MultiEffect {
    property real amount: 0
    property color colour: "#ffffff"
    property real u: 1
    readonly property bool works: GraphicsInfo.api !== GraphicsInfo.Software
    visible: works && amount > 0
    autoPaddingEnabled: true
    shadowEnabled: visible
    shadowColor: colour
    shadowBlur: 1
    blurMax: Math.max(2, Math.min(64, Math.round(64 * amount / 100 * Math.max(u, 0.3))))
    shadowScale: 1
    shadowOpacity: 1
    shadowHorizontalOffset: 0
    shadowVerticalOffset: 0
}
