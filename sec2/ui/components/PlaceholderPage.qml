import QtQuick
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    property string heading: ""
    property string description: ""
    color: Studio.Theme.background

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - 80, 460)
        spacing: 14
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: heading
            color: Studio.Theme.primaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 23
            font.weight: Font.Bold
        }
        Text {
            Layout.fillWidth: true
            text: description
            color: Studio.Theme.secondaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 13
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: "This module is not active in the Qt preview."
            color: Studio.Theme.warning
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 11
        }
    }
}
