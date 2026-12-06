import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

ScrollView {
    id: root
    clip: true
    contentWidth: availableWidth
    ColumnLayout {
        width: root.availableWidth; spacing: 12
        Item { Layout.preferredHeight: 12 }
        Text { text: "Help & Support"; color: Studio.Theme.primaryText; font.pixelSize: 24; font.bold: true; Layout.leftMargin: 20 }
        Text { text: "Unified Support Manager"; color: Studio.Theme.secondaryText; Layout.leftMargin: 20 }
        Rectangle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            implicitHeight: details.implicitHeight + 28
            color: Studio.Theme.surface; radius: 8; border.color: Studio.Theme.border
            ColumnLayout {
                id: details
                anchors.fill: parent; anchors.margins: 14; spacing: 10
                Text { text: "Report a bug"; color: Studio.Theme.primaryText; font.bold: true }
                Text { text: "Review diagnostic files in the existing secure report editor before sending. Nothing is sent automatically."; color: Studio.Theme.secondaryText; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                StudioButton { text: "Open report editor"; accent: true; onClicked: studioServices.reportBug() }
                Text { text: studioServices.previousDiagnostics ? "Previous unclean session diagnostics available" : "No previous session diagnostics"; color: Studio.Theme.secondaryText; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                StudioButton { text: "Discard previous diagnostics"; visible: studioServices.previousDiagnostics; onClicked: studioServices.discardDiagnostics() }
            }
        }
        StudioButton { text: "Ask a question / suggest a feature"; Layout.leftMargin: 20; onClicked: studioServices.openSupportLink("community") }
        StudioButton { text: "Community discussions"; Layout.leftMargin: 20; onClicked: studioServices.openSupportLink("discussions") }
        StudioButton { text: "Documentation"; Layout.leftMargin: 20; onClicked: studioServices.openSupportLink("docs") }
        Text { text: "Seiren Emote Controller " + studioState.previewVersion; color: Studio.Theme.secondaryText; Layout.leftMargin: 20 }
    }
}
