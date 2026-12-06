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
                text: studioState.deviceStatus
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
                text: "N O W   P L A Y I N G"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
            }
            Text {
                text: studioState.playing ? studioState.nowPlaying : "Not playing"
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
                text: studioState.playing ? "LIVE · HID PLAYBACK" : "OFFLINE PREVIEW"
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
                onMoved: studioState.setBrightness(value)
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
                onMoved: studioState.setSpeed(value)
            }
            RowLayout {
                Layout.fillWidth: true
                ComboBox {
                    id: direction
                    Layout.fillWidth: true
                    model: ["Up", "Right", "Down", "Left"]
                    currentIndex: model.indexOf(studioState.orientationText.split(" ")[0])
                    onActivated: studioState.setOrientation(currentText, mirror.checked)
                }
                CheckBox {
                    id: mirror
                    text: "Mirror"
                    checked: studioState.orientationText.indexOf("Mirrored") >= 0
                    onToggled: studioState.setOrientation(direction.currentText, checked)
                }
            }
            StudioButton {
                Layout.fillWidth: true
                Layout.topMargin: 4
                text: "■  Stop playback"
                enabled: studioState.previewName !== ""
                onClicked: studioState.stopPlayback()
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
