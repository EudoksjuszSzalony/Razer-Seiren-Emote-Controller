import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    id: root
    property bool panelOpen: true
    property bool canTogglePanel: true
    property int density: 1
    signal togglePanel()
    color: Studio.Theme.background

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 16
        anchors.topMargin: 16
        anchors.bottomMargin: 10
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    text: "Emote Library"
                    color: Studio.Theme.primaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 24
                    font.weight: Font.Bold
                }
                Text {
                    text: libraryModel.count + " emotes in your collection"
                    color: Studio.Theme.secondaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 11
                }
            }
            StudioButton {
                text: "+ Add emote"
                accent: true
                onClicked: studioState.addEmotes()
            }
            StudioButton {
                visible: root.canTogglePanel
                text: root.panelOpen ? "»" : "«"
                subdued: true
                implicitWidth: 34
                ToolTip.visible: hovered
                ToolTip.text: root.panelOpen ? "Hide device panel" : "Show device panel"
                onClicked: root.togglePanel()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            TextField {
                id: searchField
                Layout.fillWidth: true
                implicitHeight: 36
                placeholderText: "⌕  Search your emotes…"
                placeholderTextColor: Studio.Theme.secondaryText
                color: Studio.Theme.primaryText
                selectionColor: Studio.Theme.selected
                selectedTextColor: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 12
                background: Rectangle {
                    color: Studio.Theme.surface
                    border.color: searchField.activeFocus ? Studio.Theme.accent : Studio.Theme.border
                    border.width: 1
                    radius: 7
                }
                onTextChanged: libraryFilter.query = text
            }
            StudioButton {
                text: "⋯"
                implicitWidth: 36
                onClicked: manageMenu.open()
                Menu {
                    id: manageMenu
                    MenuItem { text: "Open media folder"; onTriggered: studioState.openMediaFolder() }
                    MenuItem { text: "Refresh library"; onTriggered: studioState.refreshLibrary() }
                    MenuSeparator {}
                    MenuItem { text: "Import Streamer Companion (classic UI)"; enabled: false }
                }
            }
        }
        Shortcut {
            sequence: "Ctrl+F"
            enabled: root.visible
            onActivated: searchField.forceActiveFocus()
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 5
            StudioButton {
                text: "All emotes"
                accent: libraryFilter.category === "all"
                onClicked: libraryFilter.category = "all"
            }
            StudioButton {
                text: "Animated"
                accent: libraryFilter.category === "animated"
                onClicked: libraryFilter.category = "animated"
            }
            StudioButton {
                text: "Static"
                accent: libraryFilter.category === "static"
                onClicked: libraryFilter.category = "static"
            }
            StudioButton {
                text: "Favorites"
                enabled: false
                ToolTip.visible: hovered
                ToolTip.text: "Planned for UI-02"
            }
            Item { Layout.fillWidth: true }
            StudioButton {
                text: ["Compact", "Standard", "Large"][root.density] + " ▾"
                subdued: true
                onClicked: densityMenu.open()
                Menu {
                    id: densityMenu
                    MenuItem { text: "Compact"; onTriggered: root.density = 0 }
                    MenuItem { text: "Standard"; onTriggered: root.density = 1 }
                    MenuItem { text: "Large"; onTriggered: root.density = 2 }
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            GridView {
                id: grid
                anchors.fill: parent
                clip: true
                model: libraryFilter
                cellWidth: [102, 122, 150][root.density]
                cellHeight: [119, 140, 171][root.density]
                currentIndex: -1
                reuseItems: true
                cacheBuffer: 300
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AsNeeded
                    width: 5
                }
                delegate: EmoteTile {
                    width: grid.cellWidth - 8
                    height: grid.cellHeight - 8
                    emoteName: model.emoteName
                    emoteUrl: model.emoteUrl
                    isAnimated: model.isAnimated
                    selected: grid.currentIndex === index
                    onClicked: grid.currentIndex = index
                }
            }
            ColumnLayout {
                visible: libraryFilter.visibleCount === 0
                anchors.centerIn: parent
                spacing: 8
                Text {
                    text: libraryModel.count === 0 ? "Your library is empty" : "No matching emotes"
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 17
                    font.weight: Font.DemiBold
                    color: Studio.Theme.primaryText
                    Layout.alignment: Qt.AlignHCenter
                }
                Text {
                    text: libraryModel.count === 0 ? "Use Add emote to import PNG or GIF files." : "Try another search or filter."
                    color: Studio.Theme.secondaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 12
                    Layout.alignment: Qt.AlignHCenter
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Text {
                text: libraryFilter.visibleCount + " of " + libraryModel.count + " emotes"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
            }
            Item { Layout.fillWidth: true }
            Text {
                text: studioState.status
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
                elide: Text.ElideRight
            }
        }
    }
}
