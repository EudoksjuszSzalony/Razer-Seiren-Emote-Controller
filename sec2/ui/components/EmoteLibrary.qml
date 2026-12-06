import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    id: root
    property int density: 1
    property string selectedFile: ""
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
                          + (libraryModel.pendingCount > 0
                             ? "  ·  Reading frames: " + libraryModel.pendingCount
                             : "")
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
            StudioIconButton {
                id: libraryActionsButton
                glyph: Qt.resolvedUrl("../assets/icons/more-horizontal.svg")
                hint: "Library actions"
                onClicked: manageMenu.open()

                StudioMenu {
                    id: manageMenu
                    objectName: "libraryActionsMenu"
                    x: libraryActionsButton.width - width
                    y: libraryActionsButton.height + 5
                    StudioMenuItem {
                        text: "Open media folder"
                        onTriggered: studioState.openMediaFolder()
                    }
                    StudioMenuItem {
                        text: "Refresh library"
                        onTriggered: studioState.refreshLibrary()
                    }
                    MenuSeparator {
                        contentItem: Rectangle {
                            implicitHeight: 1
                            color: Studio.Theme.border
                        }
                    }
                    StudioMenuItem {
                        text: "Import Streamer Companion"
                        enabled: false
                    }
                }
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
                filterSelected: libraryFilter.category === "all"
                subdued: true
                onClicked: libraryFilter.category = "all"
            }
            StudioButton {
                text: "Animated"
                filterSelected: libraryFilter.category === "animated"
                subdued: true
                onClicked: libraryFilter.category = "animated"
            }
            StudioButton {
                text: "Static"
                filterSelected: libraryFilter.category === "static"
                subdued: true
                onClicked: libraryFilter.category = "static"
            }
            StudioButton {
                text: "Favorites"
                subdued: true
                enabled: false
                ToolTip.visible: hovered
                ToolTip.text: "Planned for UI-02"
            }
            Item { Layout.fillWidth: true }
            StudioButton {
                id: sortButton
                visible: root.width >= 630
                text: "Sort: " + (libraryFilter.sortMode === "default" ? "Default"
                              : libraryFilter.sortMode === "name-asc" ? "Name A–Z" : "Name Z–A") + " ▾"
                subdued: true
                onClicked: sortMenu.open()
                StudioMenu {
                    id: sortMenu
                    objectName: "sortStudioMenu"
                    x: sortButton.width - width
                    y: sortButton.height + 5
                    StudioMenuItem {
                        text: "Default order"
                        checkable: true
                        checked: libraryFilter.sortMode === "default"
                        onTriggered: libraryFilter.sortMode = "default"
                    }
                    StudioMenuItem {
                        text: "Name A–Z"
                        checkable: true
                        checked: libraryFilter.sortMode === "name-asc"
                        onTriggered: libraryFilter.sortMode = "name-asc"
                    }
                    StudioMenuItem {
                        text: "Name Z–A"
                        checkable: true
                        checked: libraryFilter.sortMode === "name-desc"
                        onTriggered: libraryFilter.sortMode = "name-desc"
                    }
                }
            }
            StudioButton {
                id: densityButton
                text: ["Compact", "Standard", "Large"][root.density] + " ▾"
                subdued: true
                onClicked: densityMenu.open()
                StudioMenu {
                    id: densityMenu
                    objectName: "densityStudioMenu"
                    x: densityButton.width - width
                    y: densityButton.height + 5
                    StudioMenuItem {
                        text: "Compact"
                        checkable: true
                        checked: root.density === 0
                        onTriggered: root.density = 0
                    }
                    StudioMenuItem {
                        text: "Standard"
                        checkable: true
                        checked: root.density === 1
                        onTriggered: root.density = 1
                    }
                    StudioMenuItem {
                        text: "Large"
                        checkable: true
                        checked: root.density === 2
                        onTriggered: root.density = 2
                    }
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            GridView {
                id: grid
                objectName: "emoteGrid"
                anchors.fill: parent
                clip: true
                model: libraryFilter

                // Fit complete columns into the current viewport. Reflow only the
                // GridView layout; delegate images retain the same cached source.
                readonly property int preferredCellWidth: [102, 122, 150][root.density]
                readonly property int columnCount: Math.max(1,
                    Math.floor(Math.max(0, width) / preferredCellWidth))
                cellWidth: width > 0 ? width / columnCount : preferredCellWidth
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
                    fileName: model.fileName
                    frameCount: model.frameCount
                    isAnimated: model.isAnimated
                    // A stable file identity survives proxy sorting and filtering.
                    selected: root.selectedFile === model.fileName
                    onClicked: {
                        root.selectedFile = model.fileName
                        grid.currentIndex = index
                        studioState.selectPreview(model.fileName)
                    }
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
