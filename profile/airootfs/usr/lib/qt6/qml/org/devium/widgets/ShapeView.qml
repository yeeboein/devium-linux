// One of the shapes in Shapes.js, in two colours, filled or as a line, with light around it if you like.
import QtQuick
import QtQuick.Effects
import "Shapes.js" as Shapes

Item {
    id: v
    property string shape: "square"
    property color colour: "#8fb4d8"
    property color colour2: colour
    property string way: "across"
    property real line: 0            // 0: filled
    property real round: 0           // for the square: 0 to 50
    property real glow: 0
    property real u: 1
    Canvas {
        id: art
        anchors.fill: parent
        visible: !(v.glow > 0 && light.works)
        readonly property string look: [v.shape, v.colour, v.colour2, v.way, v.line, v.round, width, height].join()
        onLookChanged: requestPaint()
        onPaint: {
            const c = getContext("2d"), w = width, h = height
            c.reset()
            if (w < 1 || h < 1) return
            const g = v.way === "down" ? c.createLinearGradient(0, 0, 0, h) : v.way === "corner" ? c.createLinearGradient(0, 0, w, h) : c.createLinearGradient(0, 0, w, 0)
            g.addColorStop(0, v.colour)
            g.addColorStop(1, v.colour2)
            c.beginPath()
            if (v.shape === "square" || !Shapes.PATHS[v.shape]) {
                const r = Math.min(w, h) * v.round / 100
                c.roundedRect(0, 0, w, h, r, r)
            } else {
                for (const part of Shapes.PATHS[v.shape].match(/[MLCZ][^MLCZ]*/g)) {
                    const n = (part.slice(1).match(/-?[\d.]+/g) || []).map((x, i) => Number(x) / 100 * (i % 2 ? h : w))
                    if (part[0] === "M") c.moveTo(n[0], n[1])
                    else if (part[0] === "Z") c.closePath()
                    else if (part[0] === "L") for (let i = 0; i < n.length; i += 2) c.lineTo(n[i], n[i + 1])
                    else for (let i = 0; i < n.length; i += 6) c.bezierCurveTo(n[i], n[i + 1], n[i + 2], n[i + 3], n[i + 4], n[i + 5])
                }
            }
            if (v.line > 0) { c.clip(); c.strokeStyle = g; c.lineWidth = v.line * 2; c.stroke() }
            else { c.fillStyle = g; c.fill() }
        }
    }
    Glow { id: light; anchors.fill: art; source: art; amount: v.glow; colour: v.colour; u: v.u }
}
