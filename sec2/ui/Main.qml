import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "theme" as Studio

ApplicationWindow {
    id: root
    title: "Seiren Emote Controller " + studioState.version + " — Razer Next Studio (preview)"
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

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Sidebar {
            Layout.fillHeight: true
            Layout.preferredWidth: root.compactNavigation ? 72 : 202
            compact: root.compactNavigation
            currentPage: root.currentPage
            version: studioState.version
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
                panelOpen: root.devicePanelOpen
                canTogglePanel: !root.compactDevice
                onTogglePanel: root.devicePanelOpen = !root.devicePanelOpen
            }
            PlaceholderPage {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.currentPage !== "library"
                heading: root.currentPage === "streaming" ? "Streaming"
                       : root.currentPage === "devices" ? "Devices"
                       : root.currentPage === "settings" ? "Settings" : "Help & Support"
                description: root.currentPage === "streaming"
                           ? "Streaming events and integrations are planned after the new core UI is stable."
                           : root.currentPage === "devices"
                           ? "Device detection, HID state and per-device controls will be connected in UI-03/04."
                           : root.currentPage === "settings"
                           ? "The classic application still manages settings, tray and updates during migration."
                           : "The existing USM support flow remains available in the classic application."
            }
            CompactBar {
                visible: root.compactDevice
                Layout.fillWidth: true
                Layout.preferredHeight: root.compactDevice ? 55 : 0
            }
        }
        DevicePanel {
            visible: !root.compactDevice && root.devicePanelOpen
            Layout.fillHeight: true
            Layout.preferredWidth: visible ? 310 : 0
            Layout.leftMargin: visible ? 0 : 0
            Layout.rightMargin: visible ? 9 : 0
            Layout.topMargin: visible ? 9 : 0
            Layout.bottomMargin: visible ? 9 : 0
        }
    }
}
