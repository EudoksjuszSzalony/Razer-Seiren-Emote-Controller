import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

ScrollView {
    id: root
    clip: true
    contentWidth: availableWidth
    ColumnLayout {
        width: root.availableWidth
        spacing: 12
        anchors.margins: 20
        Item { Layout.preferredHeight: 12 }
        Text { text: "Settings"; color: Studio.Theme.primaryText; font.pixelSize: 24; font.bold: true; Layout.leftMargin: 20 }
        Text { text: "Application and Windows integration"; color: Studio.Theme.secondaryText; Layout.leftMargin: 20 }
        SettingsToggle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            title: "Start with Windows"; detail: "Use the existing SEC Windows startup registration. Enabling selects this installation of SEC."
            checked: studioServices.autostart; enabled: studioServices.autostartAvailable
            onToggled: studioServices.setAutostart(checked)
        }
        SettingsToggle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            title: "Clear display on exit"; detail: "Turn off the matrix when SEC exits, not when the window closes."
            checked: studioState.clearOnExit; onToggled: studioState.setSetting("clear_on_exit", checked)
        }
        SettingsToggle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            title: "Animated tray icon"; detail: "Show the current emote in the Windows notification area."
            checked: studioState.animatedTray; onToggled: studioState.setSetting("animated_tray", checked)
        }
        SettingsToggle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            title: "Automatic update checks"; detail: "Check at startup and once daily."
            checked: studioState.automaticUpdates; onToggled: studioState.setSetting("update_check", checked)
        }
        Rectangle {
            Layout.fillWidth: true; Layout.leftMargin: 20; Layout.rightMargin: 20
            implicitHeight: updateContent.implicitHeight + 28
            color: Studio.Theme.surface; radius: 8; border.color: Studio.Theme.border
            ColumnLayout {
                id: updateContent
                anchors.fill: parent; anchors.margins: 14; spacing: 8
                Text { text: "Updates · " + studioState.previewVersion; color: Studio.Theme.primaryText; font.bold: true }
                Text { text: studioServices.updateText; color: Studio.Theme.secondaryText }
                Text { text: studioServices.canInstallUpdates ? "Verified updates are installed only after approval." : studioState.stableBuild ? "Install SEC to enable automatic update installation." : "Preview builds do not install production updates automatically."; color: Studio.Theme.secondaryText; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                Flow {
                    Layout.fillWidth: true; spacing: 8
                    StudioButton { text: "Check for updates"; accent: true; enabled: !studioServices.updateBusy; onClicked: studioServices.checkUpdates() }
                    StudioButton { text: "Install verified update"; accent: true; visible: studioServices.canInstallUpdates && studioServices.updateAvailable; enabled: !studioServices.updateBusy; onClicked: studioServices.installUpdate() }
                    StudioButton { text: "GitHub releases"; onClicked: studioServices.openReleases() }
                }
            }
        }
        Item { Layout.preferredHeight: 12 }
    }
}
