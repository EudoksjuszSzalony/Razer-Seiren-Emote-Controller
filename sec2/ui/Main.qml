import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "theme" as Studio

ApplicationWindow {
    id: root
    title: "Seiren Emote Controller " + studioState.previewVersion + (studioState.stableBuild ? "" : " — Razer Next Studio (preview)")
    visible: true
    width: 1280
    height: 765
    minimumWidth: 720
    minimumHeight: 540
    color: Studio.Theme.background

    property string currentPage: "library"
    property bool devicePanelOpen: true
    readonly property bool compactNavigation: width < 1250
    readonly property bool compactDevice: width < 1000
    readonly property bool showCompactBar: compactDevice || !devicePanelOpen

    function showDevicePreview() {
        if (compactDevice)
            previewDrawer.open()
        else
            devicePanelOpen = true
    }

    function collapseDevicePreview() {
        if (compactDevice)
            previewDrawer.close()
        else
            devicePanelOpen = false
    }

    onClosing: function(close) {
        if (studioServices.hideOnClose) {
            close.accepted = false
            root.hide()
        } else {
            studioServices.quit()
        }
    }

    onCompactDeviceChanged: {
        if (!compactDevice)
            previewDrawer.close()
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Sidebar {
            Layout.fillHeight: true
            Layout.preferredWidth: root.compactNavigation ? 72 : 202
            compact: root.compactNavigation
            currentPage: root.currentPage
            version: studioState.previewVersion
            stableBuild: studioState.stableBuild
            onPageSelected: function(page) { root.currentPage = page }
        }
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 1
            color: Studio.Theme.border
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            EmoteLibrary {
                objectName: "libraryPage"
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.currentPage === "library"
            }
            SettingsPage {
                objectName: "settingsPage"
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: root.currentPage === "settings"
            }
            SupportPage {
                objectName: "supportPage"
                Layout.fillWidth: true; Layout.fillHeight: true
                visible: root.currentPage === "support"
            }
            PlaceholderPage {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.currentPage === "streaming" || root.currentPage === "devices"
                heading: root.currentPage === "streaming" ? "Streaming"
                       : root.currentPage === "devices" ? "Devices"
                       : root.currentPage === "settings" ? "Settings" : "Help & Support"
                description: root.currentPage === "streaming"
                           ? "Streaming events and integrations are planned after the new core UI is stable."
                           : root.currentPage === "devices"
                           ? "Seiren Emote playback is available in Device preview. Additional device management is planned for a future release."
                           : root.currentPage === "settings"
                           ? "The classic application still manages settings, tray and updates during migration."
                           : "The existing USM support flow remains available in the classic application."
            }
            CompactBar {
                objectName: "bottomDeviceBar"
                visible: root.showCompactBar
                Layout.fillWidth: true
                Layout.preferredHeight: visible ? 68 : 0
                onPreviewRequested: root.showDevicePreview()
            }
        }
        DevicePanel {
            objectName: "desktopDevicePanel"
            visible: !root.compactDevice && root.devicePanelOpen
            Layout.fillHeight: true
            Layout.preferredWidth: visible ? 310 : 0
            Layout.rightMargin: visible ? 9 : 0
            Layout.topMargin: visible ? 9 : 0
            Layout.bottomMargin: visible ? 9 : 0
            onCollapseRequested: root.collapseDevicePreview()
        }
    }

    Drawer {
        id: previewDrawer
        objectName: "devicePreviewDrawer"
        parent: Overlay.overlay
        edge: Qt.RightEdge
        width: Math.min(350, root.width - 28)
        height: root.height
        modal: true
        interactive: root.compactDevice
        padding: 8
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

        background: Rectangle {
            color: Studio.Theme.navigation
            border.color: Studio.Theme.border
            border.width: 1
        }
        contentItem: DevicePanel {
            objectName: "drawerDevicePanel"
            onCollapseRequested: previewDrawer.close()
        }
    }
}
