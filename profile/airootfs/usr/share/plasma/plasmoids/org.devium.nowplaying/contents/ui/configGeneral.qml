import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

// On the desktop you pick how it looks, in a panel what is on it.
KCM.SimpleKCM {
    id: page
    readonly property bool inPanel: Plasmoid.formFactor !== PlasmaCore.Types.Planar
    property string cfg_look
    property string cfg_buttons
    property alias cfg_lyrics: lyrics.checked
    property alias cfg_cover: cover.checked
    property alias cfg_text: text.checked
    property alias cfg_widest: widest.value
    property alias cfg_line: line.checked
    property alias cfg_hide: hide.checked
    Kirigami.FormLayout {
        QQC2.ComboBox {
            visible: !page.inPanel
            Kirigami.FormData.label: "Look:"
            textRole: "text"; valueRole: "value"
            model: [{value: "card", text: "Card"}, {value: "cover", text: "Big cover"}, {value: "slim", text: "Slim bar"}]
            onActivated: page.cfg_look = currentValue
            Component.onCompleted: currentIndex = Math.max(0, indexOfValue(page.cfg_look))
        }
        QQC2.CheckBox { id: lyrics; text: "Show the words of the song (looked up on lrclib.net)" }
        QQC2.CheckBox { id: cover; visible: page.inPanel; text: "Show the cover" }
        QQC2.CheckBox { id: text; visible: page.inPanel; text: "Show the song and the artist" }
        QQC2.SpinBox { id: widest; visible: page.inPanel; enabled: text.checked; Kirigami.FormData.label: "Widest text (pixels):"; from: 60; to: 600; stepSize: 20 }
        QQC2.ComboBox {
            visible: page.inPanel
            Kirigami.FormData.label: "Buttons:"
            textRole: "text"; valueRole: "value"
            model: [{value: "all", text: "Back, play and next"}, {value: "play", text: "Only play"}, {value: "none", text: "None"}]
            onActivated: page.cfg_buttons = currentValue
            Component.onCompleted: currentIndex = Math.max(0, indexOfValue(page.cfg_buttons))
        }
        QQC2.CheckBox { id: line; visible: page.inPanel; text: "A line that shows how far the song is" }
        QQC2.CheckBox { id: hide; visible: page.inPanel; text: "Hide it when nothing is playing" }
    }
}
