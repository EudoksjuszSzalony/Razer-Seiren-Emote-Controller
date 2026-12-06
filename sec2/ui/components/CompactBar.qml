import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    color: Studio.Theme.devicePanel
    height: 55
    border.color: Studio.Theme.border
    border.width: 1

    RowLayout {
        anchors.fill: parent
        anchors.margins: 12
        spacing: 12
        Image {
            source: Qt.resolvedUrl("../assets/icons/mic.svg")
            Layout.preferredWidth: 22
            Layout.preferredHeight: 22
        }
        Column {
            spacing: 2
            Text {
                text: "Razer Seiren Emote"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 11
                font.weight: Font.DemiBold
            }
            Text {
                text: "HID integration pending"
                color: Studio.Theme.warning
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 10
            }
        }
        Item { Layout.fillWidth: true }
        Text {
            text: studioState.brightnessText + "  ·  " + studioState.speedText
            color: Studio.Theme.secondaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 11
        }
    }
}
