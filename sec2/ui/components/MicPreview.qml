import QtQuick
import "../theme" as Studio

Item {
    id: root
    implicitWidth: 240
    implicitHeight: 204

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        x: 0
        y: 1
        width: 99
        height: 139
        radius: 28
        color: "#202723"
        border.width: 1
        border.color: "#3C4B40"

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 8
            width: parent.width - 13
            height: 92
            radius: 20
            color: "#171C19"
            border.width: 1
            border.color: "#354037"
            Grid {
                anchors.centerIn: parent
                columns: 8
                rows: 8
                spacing: 2.5
                Repeater {
                    model: 64
                    Rectangle {
                        width: 5
                        height: 5
                        radius: 1
                        color: "#2B332D"
                    }
                }
            }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 12
            text: "RAZER"
            font.pixelSize: 9
            font.letterSpacing: 2
            color: "#5B6E5F"
        }
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 139
        width: 12
        height: 35
        radius: 3
        color: "#333C34"
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 169
        width: 107
        height: 12
        radius: 6
        color: "#303A33"
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 179
        width: 126
        height: 13
        radius: 6
        color: "#202923"
        border.color: "#38473B"
    }
}
