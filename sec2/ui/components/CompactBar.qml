import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    id: root
    objectName: "compactDeviceBar"
    signal previewRequested()

    color: Studio.Theme.devicePanel
    border.color: Studio.Theme.border
    border.width: 1
    implicitHeight: 68

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        spacing: 12

        Rectangle {
            Layout.preferredWidth: 50
            Layout.preferredHeight: 50
            color: "#080B09"
            radius: 6
            border.color: Studio.Theme.border
            clip: true
            Grid {
                anchors.centerIn: parent
                visible: studioState.previewReady
                columns: 8
                spacing: 0
                Repeater {
                    model: 64
                    Rectangle {
                        required property int index
                        width: 6; height: 6
                        color: studioState.previewColors[index] || "#000000"
                    }
                }
            }
            Image {
                anchors.centerIn: parent
                visible: !studioState.previewReady
                source: Qt.resolvedUrl("../assets/icons/mic.svg")
                width: 22; height: 22
            }
        }

        ColumnLayout {
            spacing: 3
            Layout.preferredWidth: root.width < 580 ? 115 : 148
            Text {
                text: "Razer Seiren Emote"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 11
                font.weight: Font.DemiBold
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                text: studioState.playing ? studioState.nowPlaying : studioState.hasSelection ? studioState.previewName + " · stopped" : studioState.deviceStatus
                color: studioState.previewName !== ""
                       ? Studio.Theme.secondaryText : Studio.Theme.warning
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        Item { Layout.fillWidth: true; Layout.minimumWidth: 2 }

        ColumnLayout {
            visible: root.width >= 470
            Layout.preferredWidth: 92
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: "Brightness"
                    color: Studio.Theme.secondaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 9
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: studioState.brightnessText
                    color: Studio.Theme.accent
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 9
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 4
                color: Studio.Theme.inactive
                radius: 2
                Rectangle {
                    width: parent.width * Math.max(0, Math.min(1,
                        studioState.brightnessValue))
                    height: parent.height
                    radius: 2
                    color: Studio.Theme.accent
                }
            }
        }

        ColumnLayout {
            visible: root.width >= 590
            Layout.preferredWidth: 92
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: "Speed"
                    color: Studio.Theme.secondaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 9
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: studioState.speedText
                    color: Studio.Theme.secondaryText
                    font.family: Studio.Theme.fontFamily
                    font.pixelSize: 9
                }
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 4
                color: Studio.Theme.inactive
                radius: 2
                Rectangle {
                    width: parent.width * Math.max(0, Math.min(1,
                        (studioState.speedValue - 0.25) / 2.75))
                    height: parent.height
                    radius: 2
                    color: Studio.Theme.accent
                }
            }
        }

        PreviewButton {
            objectName: "previewDeviceButton"
            Layout.preferredWidth: 152
            Layout.minimumWidth: 152
            onClicked: root.previewRequested()
        }
    }
}
