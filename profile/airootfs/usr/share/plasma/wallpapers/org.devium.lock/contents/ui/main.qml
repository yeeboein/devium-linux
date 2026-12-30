// The lock screen you design in Devium Tools: this is only the background, KDE's own password box is on top of it.
// It never goes online: the weather is in a file that was fetched before (usr/lib/devium/lock_screen.py).
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support
import org.devium.widgets

WallpaperItem {
    id: root
    readonly property var design: { try { return JSON.parse(root.configuration.Design) } catch (e) { return {} } }
    readonly property var items: design.items || [{type: "clock", x: 0.5, y: 0.2, size: 100}]
    readonly property var back: design.back || ({})
    property var sys: ({})
    property var song: ({})
    property var sky: ({ok: false, error: "The weather comes in a moment"})
    readonly property var feeds: ({name: design.name || "", folder: design.folder || "", battery: sys, music: song, weather: sky, me: design.me || ""})
    function has(kind) { return items.some(i => i.type === kind || kind === "battery" && i.type === "text" && /[{]battery[}]/.test(i.text)) }
    KdeBox { screen: root.parent; item: root.items.find(i => i.type === "password") || ({}); u: Math.min(root.width / 1920, root.height / 1080) }

    Binding { target: Theme; property: "accent"; value: Kirigami.Theme.highlightColor }
    Plasma5Support.DataSource {
        id: ask
        engine: "executable"
        onNewData: (source, d) => {
            disconnectSource(source)
            let v = null
            try { v = JSON.parse(d["stdout"]) } catch (e) { return }
            if (source.indexOf(" sys") > 0) root.sys = v
            else if (source.indexOf(" nowplaying") > 0) root.song = v
            else root.sky = Weather.model(v.answer, {name: v.name}, v.imperial)
        }
    }
    Timer { interval: 60000; running: root.has("battery"); repeat: true; triggeredOnStart: true; onTriggered: ask.connectSource("/usr/lib/devium/widget-data sys") }
    Timer { interval: root.song.title ? 2000 : 6000; running: root.has("music"); repeat: true; triggeredOnStart: true; onTriggered: ask.connectSource("/usr/lib/devium/widget-data nowplaying quiet") }
    Timer { interval: 300000; running: root.has("weather"); repeat: true; triggeredOnStart: true; onTriggered: ask.connectSource("cat '" + String(root.design.weather || "").replace(/'/g, "'\\''") + "'") }

    LockBack {
        anchors.fill: parent
        back: root.back
        picture: root.back.kind === "colour" ? "" : root.back.picture ? root.design.folder + "/" + root.back.picture : (root.design.ours || "/usr/share/wallpapers/DeviumLock/contents/images/1920x1080.jpg")
    }
    Repeater {
        model: root.items.filter(i => i.type !== "password")
        LockItem {
            required property var modelData
            item: modelData
            feeds: root.feeds
            u: Math.min(root.width / 1920, root.height / 1080)
            rotation: modelData.turn || 0
            x: root.width * modelData.x - width / 2
            y: root.height * modelData.y - height / 2
        }
    }
}
