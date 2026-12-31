// The music player that's on, as KDE knows it. It tells us when something changes, so nothing runs while you listen.
import QtQuick
import org.kde.plasma.private.mpris as Mpris

Item {
    id: me
    readonly property var player: model.currentPlayer
    readonly property string title: player?.track ?? ""
    readonly property int status: player?.playbackStatus ?? 0
    readonly property bool canBack: player?.canGoPrevious ?? false
    readonly property bool canNext: player?.canGoNext ?? false
    readonly property bool canSeek: (player?.canSeek ?? false) && (player?.length ?? 0) > 0
    // the same names as `widget-data nowplaying` uses
    readonly property var info: title === "" ? ({}) : ({
        title: title, artist: player.artist, album: player.album, art: player.artUrl, player: player.identity, canSeek: canSeek,
        status: status === Mpris.PlaybackStatus.Playing ? "Playing" : "Paused", position: player.position / 1000000, length: player.length / 1000000})
    Mpris.Mpris2Model { id: model }
    function control(what) {
        if (!player) return
        if (what === "playpause") player.PlayPause()
        else if (what === "next") player.Next()
        else if (what === "previous") player.Previous()
        else if (what === "open") player.Raise()
    }
    function seek(seconds) { if (canSeek) player.position = Math.round(seconds * 1000000) }
    function louder(by) { if (player) player.changeVolume(by, true) }
    function look() { if (player) player.updatePosition() }      // where it is now: players don't say that by themselves
    onTitleChanged: look()
    onStatusChanged: look()
}
