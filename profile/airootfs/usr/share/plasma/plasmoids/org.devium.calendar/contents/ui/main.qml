import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.devium.widgets

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: Plasmoid.formFactor === PlasmaCore.Types.Planar ? fullRepresentation : compactRepresentation
    // the accent colour picked in Devium Tools > Make it yours (KDE's highlight colour)
    Binding { target: Theme; property: "accent"; value: Kirigami.Theme.highlightColor }
    toolTipMainText: "Calendar"
    toolTipSubText: Qt.formatDate(new Date(), Qt.locale().dateFormat(Locale.LongFormat))
    fullRepresentation: CalendarView {
        Layout.minimumWidth: 290; Layout.minimumHeight: 292
        Layout.preferredWidth: 290; Layout.preferredHeight: 292
    }
}
