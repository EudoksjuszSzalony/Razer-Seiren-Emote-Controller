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
                Layout.preferredHeight: 197
                Layout.topMargin: 8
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
                text: "N O W  P L A Y I N G"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
            }
            Text {
                text: "Not available in UI preview"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 12
            }
            Text {
                text: "Playback / HID integration is planned for UI-04"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
                Layout.bottomMargin: 9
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
            Slider {
                Layout.fillWidth: true
                Layout.preferredHeight: 18
                enabled: false
                from: 0.1
                to: 1.0
                value: parseFloat(studioState.brightnessText) / 100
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
            Slider {
                Layout.fillWidth: true
                Layout.preferredHeight: 18
                enabled: false
                from: 0.25
                to: 3.0
                value: parseFloat(studioState.speedText)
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
                text: "Static silhouette · 64-pixel preview in UI-03"
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }
}
