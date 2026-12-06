import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    id: root
    signal collapseRequested()
    color: Studio.Theme.devicePanel
    border.color: Studio.Theme.border
    border.width: 1
    radius: 9

    Flickable {
        anchors.fill: parent
        anchors.margins: 15
        clip: true
        contentWidth: width
        contentHeight: body.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { width: 4; policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: body
            width: parent.width
            spacing: 9

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Text {
                    text: "Device preview"
                    Layout.fillWidth: true
                    color: Studio.Theme.primaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }

                StudioIconButton {
                    id: collapseButton
                    objectName: "collapseDeviceButton"
                    glyph: Qt.resolvedUrl("../assets/icons/panel-collapse.svg")
                    hint: "Collapse device preview"
                    subtle: true
                    onClicked: root.collapseRequested()
                }
            }
            Text {
                text: "○  Device connection not started"
                color: Studio.Theme.warning
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
            }
            MicPreview {
                Layout.fillWidth: true
                Layout.preferredHeight: 250
                Layout.topMargin: 4
                colors: studioState.previewColors
                previewReady: studioState.previewReady
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "Razer Seiren Emote"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 14
                font.weight: Font.Bold
            }
            Text {
                Layout.alignment: Qt.AlignHCenter
                text: "8 × 8 RGB LED matrix"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                Layout.topMargin: 9
                Layout.bottomMargin: 3
                color: Studio.Theme.border
            }
            Text {
                text: "S E L E C T E D   P R E V I E W"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
            }
            Text {
                text: studioState.previewName !== ""
                      ? studioState.previewName : "Select an emote"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 12
                font.weight: Font.DemiBold
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                text: studioState.previewStatus
                color: studioState.previewReady
                       ? Studio.Theme.secondaryText : Studio.Theme.warning
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            Text {
                text: "UI PREVIEW · NOT PLAYING · HID INACTIVE"
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 8
                font.letterSpacing: 0.6
                Layout.bottomMargin: 7
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: "Brightness"
                    color: Studio.Theme.primaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 11
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: studioState.brightnessText
                    color: Studio.Theme.accent
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 11
                }
            }
            StudioValueBar {
                Layout.fillWidth: true
                value: studioState.brightnessValue
                minimum: 0.1
                maximum: 1.0
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: "Playback speed"
                    color: Studio.Theme.primaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 11
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: studioState.speedText
                    color: Studio.Theme.accent
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 11
                }
            }
            StudioValueBar {
                Layout.fillWidth: true
                value: studioState.speedValue
                minimum: 0.25
                maximum: 3.0
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 37
                radius: 7
                color: Studio.Theme.surface
                border.color: Studio.Theme.border
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 9
                    Text {
                        text: "Display orientation"
                        color: Studio.Theme.primaryText
                        font.family: Studio.Theme.fontFamily
                        font.pixelSize: 11
                    }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: studioState.orientationText
                        color: Studio.Theme.secondaryText
                        font.family: Studio.Theme.fontFamily
                        font.pixelSize: 11
                    }
                }
            }
            StudioButton {
                Layout.fillWidth: true
                Layout.topMargin: 4
                text: "■  Stop playback"
                enabled: false
                ToolTip.visible: hovered
                ToolTip.text: "Available after HID integration"
            }
            Text {
                Layout.fillWidth: true
                Layout.topMargin: 4
                horizontalAlignment: Text.AlignHCenter
                text: studioState.previewReady
                      ? "64-pixel preview uses current brightness and orientation"
                      : "64-pixel matrix ready · choose an emote in the library"
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }
}
