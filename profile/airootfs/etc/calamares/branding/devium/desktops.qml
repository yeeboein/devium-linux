// The "Desktop" page of the installer: KDE and Xfce, and the others folded away. What you pick goes to config.packageChoice.
import QtQuick 2.15

Rectangle {
    id: page
    readonly property var main: [
        {name: "KDE Plasma", picture: "desktop-kde-plain.jpg", text: "The normal KDE, just like its makers ship it. Nothing changed, nothing hidden. You can add Devium's look later."},
        {name: "KDE, Devium style", picture: "desktop-kde.jpg", text: "KDE with Devium's dock, colours, icons and shortcuts already on."},
        {name: "Xfce", picture: "desktop-xfce.jpg", text: "Small and quick. The best pick for old laptops, or 4 GB of memory or less."}
    ]
    readonly property var others: [
        {name: "GNOME", picture: "desktop-gnome.jpg", text: "Clean and simple, good with a touchpad."},
        {name: "Cinnamon", picture: "desktop-cinnamon.jpg", text: "Feels like classic Windows."}
    ]
    property bool open: false
    readonly property bool otherPicked: others.some(d => d.name === config.packageChoice)
    readonly property real cell: (list.width - 2 * 12) / 3
    color: colours.window

    SystemPalette { id: colours }
    function mix(a, b, part) { return Qt.rgba(a.r + (b.r - a.r) * part, a.g + (b.g - a.g) * part, a.b + (b.b - a.b) * part, 1) }
    onOpenChanged: if (open) Qt.callLater(show)
    function show() { list.forceLayout(); down.to = Math.max(0, list.height - view.height); down.restart() }
    // coming back to this page with one of the others picked: show it
    function onActivate() { if (otherPicked) open = true }

    component Desktop: Rectangle {
        property var about
        readonly property bool picked: config.packageChoice === about.name
        function pick() { config.packageChoice = about.name }
        width: page.cell
        readonly property real wanted: inside.height + 20
        height: Math.max(...Array.from(parent.children, c => c.wanted || 0))      // all in a row the same
        radius: 12
        color: picked ? page.mix(colours.base, colours.highlight, .16) : (mouse.containsMouse ? page.mix(colours.base, colours.highlight, .07) : colours.base)
        border.width: picked || activeFocus ? 2 : 1
        border.color: picked || activeFocus ? colours.highlight : page.mix(colours.window, colours.windowText, .2)
        activeFocusOnTab: true
        Accessible.role: Accessible.RadioButton
        Accessible.name: about.name
        Accessible.description: about.text
        Accessible.checked: picked
        Accessible.onPressAction: pick()
        Keys.onSpacePressed: pick()
        Keys.onReturnPressed: pick()
        Column {
            id: inside
            x: 10; y: 10
            width: parent.width - 20
            spacing: 6
            Image {
                width: parent.width
                height: Math.round(width * .625)
                source: about.picture
                fillMode: Image.PreserveAspectCrop
                smooth: true
                mipmap: true
            }
            Text { width: parent.width; text: about.name; color: colours.windowText; font.bold: true; font.pixelSize: 15; wrapMode: Text.Wrap }
            Text { width: parent.width; text: about.text; color: colours.windowText; opacity: .8; font.pixelSize: 12; wrapMode: Text.Wrap }
        }
        MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: parent.pick() }
    }

    Flickable {
        id: view
        anchors.fill: parent
        anchors.margins: 12
        contentHeight: list.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        NumberAnimation { id: down; target: view; property: "contentY"; duration: 220; easing.type: Easing.OutCubic }

        Column {
            id: list
            width: view.width - 10
            spacing: 12
            Text { width: parent.width; text: "Pick your desktop"; color: colours.windowText; font.bold: true; font.pixelSize: 20 }
            Row {
                spacing: 12
                Repeater { model: page.main; Desktop { about: modelData } }
            }
            Rectangle {      // folded away: this line opens them
                id: more
                width: parent.width
                height: Math.max(42, label.height + 20)
                radius: 10
                color: line.containsMouse ? page.mix(colours.window, colours.highlight, .1) : "transparent"
                border.width: activeFocus ? 2 : 1
                border.color: activeFocus ? colours.highlight : page.mix(colours.window, colours.windowText, .2)
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: label.text
                Accessible.onPressAction: page.open = !page.open
                Keys.onSpacePressed: page.open = !page.open
                Keys.onReturnPressed: page.open = !page.open
                Text {
                    x: 14
                    anchors.verticalCenter: parent.verticalCenter
                    text: "\u203a"
                    rotation: page.open ? 90 : 0
                    color: colours.windowText
                    font.pixelSize: 20
                    Behavior on rotation { NumberAnimation { duration: 150 } }
                }
                Text {
                    id: label
                    x: 34
                    width: parent.width - 48
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Unsupported but working Desktop environments" + (page.otherPicked && !page.open ? "  (you picked " + config.packageChoice + ")" : "")
                    color: colours.windowText
                    font.pixelSize: 14
                    wrapMode: Text.Wrap
                }
                MouseArea { id: line; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.open = !page.open }
            }
            Text {
                visible: page.open
                width: parent.width
                text: "They work, but Devium is made for KDE and Xfce. Its docks, Spotlight, themes and keybinds are switched off on these."
                color: colours.windowText
                opacity: .8
                font.pixelSize: 12
                wrapMode: Text.Wrap
            }
            Row {
                visible: page.open
                spacing: 12
                Repeater { model: page.others; Desktop { about: modelData } }
            }
        }
    }
    Rectangle {      // there is more below
        visible: view.contentHeight > view.height + 1
        x: page.width - 9
        y: 12 + view.visibleArea.yPosition * view.height
        width: 5
        height: view.visibleArea.heightRatio * view.height
        radius: 3
        color: colours.windowText
        opacity: .35
    }
}
