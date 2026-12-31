// Now playing, for the desktop (a card, a big cover or a slim bar) and for a panel or dock (Bar.qml).
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.devium.widgets
import org.kde.plasma.plasma5support as P5Support

PlasmoidItem {
    id: root
    readonly property bool inPanel: Plasmoid.formFactor !== PlasmaCore.Types.Planar
    readonly property bool upright: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool editing: Plasmoid.containment?.corona?.editMode ?? false
    readonly property string look: inPanel ? "card" : Plasmoid.configuration.look
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.status: inPanel && Plasmoid.configuration.hide && !info.title && !editing ? PlasmaCore.Types.HiddenStatus
                     : info.title ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.PassiveStatus
    preferredRepresentation: inPanel ? compactRepresentation : fullRepresentation
    // the accent colour picked in Devium Tools > Make it yours (KDE's highlight colour)
    Binding { target: Theme; property: "accent"; value: Kirigami.Theme.highlightColor }

    readonly property var info: player.info
    readonly property bool canBack: player.canBack
    readonly property bool canNext: player.canNext
    readonly property real length: info.length || 0
    property real now: 0                // seconds into the song
    property real at: 0                 // the same, when the player last said so
    property double stamp: 0
    property var lyrics: []             // [{t: seconds, w: words}]
    readonly property string lyric: { let s = ""; for (const l of lyrics) if (l.t <= now + 0.25) s = l.w || "♪"; return s }
    readonly property bool wantsWords: Plasmoid.configuration.lyrics && look !== "slim" && (!inPanel || expanded)
    Player { id: player }
    function control(what) { player.control(what) }
    function seek(to) { player.seek(to); player.look() }
    function louder(by) { player.louder(by) }
    onInfoChanged: { at = info.position || 0; stamp = Date.now(); now = at }

    // only while a song is on. The panel's line moves once a second, the words need it more often
    Timer {
        interval: root.wantsWords && root.lyrics.length ? 250 : 1000
        repeat: true; running: root.info.status === "Playing"
        onTriggered: root.now = root.at + (Date.now() - root.stamp) / 1000
    }
    Timer { interval: 10000; repeat: true; running: root.info.status === "Playing"; onTriggered: player.look() }

    // the words, once for each song. The first time they come from the internet, so ask a few times
    readonly property string song: info.title ? info.title + "\n" + info.artist : ""
    onSongChanged: { lyrics = []; words.left = 5 }
    P5Support.DataSource {
        id: exec
        engine: "executable"
        onNewData: (source, d) => {
            disconnectSource(source)
            try {
                const v = JSON.parse(d["stdout"])
                if (v.title === root.info.title && v.lyrics) { root.lyrics = v.lyrics; words.left = 0 }
            } catch (e) {}
        }
    }
    Timer {
        id: words
        property int left: 5
        interval: 3000; repeat: true; triggeredOnStart: true
        running: root.wantsWords && left > 0 && root.info.status === "Playing"
        onTriggered: { left--; exec.connectSource("/usr/lib/devium/widget-data words") }
    }

    toolTipMainText: info.title || "Now playing"
    toolTipSubText: info.title ? (info.artist || "") : "Nothing is playing"
    toolTipTextFormat: Text.PlainText
    Plasmoid.contextualActions: [
        PlasmaCore.Action { text: "Open the music player"; icon.name: "multimedia-player"; visible: player.player?.canRaise ?? false; onTriggered: player.control("open") }
    ]

    compactRepresentation: Bar { host: root }
    fullRepresentation: Item {
        readonly property bool slim: root.look === "slim"
        readonly property bool big: root.look === "cover"
        Layout.minimumWidth: big ? 180 : 300; Layout.minimumHeight: slim ? 72 : big ? 180 : 200
        Layout.preferredWidth: big ? 280 : 340; Layout.preferredHeight: slim ? 76 : big ? 280 : 208
        Loader { anchors.fill: parent; sourceComponent: parent.slim ? slimLook : parent.big ? bigLook : cardLook }
        Component { id: slimLook; Slim { host: root } }
        Component { id: bigLook; BigCover { host: root } }
        Component {
            id: cardLook
            NowPlayingView {
                id: card
                function feed() { info = Object.assign({}, root.info, root.info.title ? {lyrics: root.lyrics, position: root.info.status === "Playing" ? root.at + (Date.now() - root.stamp) / 1000 : root.at} : {}) }
                Component.onCompleted: feed()
                Connections { target: root; function onStampChanged() { card.feed() } function onLyricsChanged() { card.feed() } }
                radius: root.inPanel ? 6 : Theme.radius      // the window has its own round corners
                glow: !root.inPanel
                color: root.inPanel ? "#242a32" : Theme.card      // in a window of its own nothing shines through
                onControl: action => root.control(action)
                onSeek: to => root.seek(to)
            }
        }
    }
}
