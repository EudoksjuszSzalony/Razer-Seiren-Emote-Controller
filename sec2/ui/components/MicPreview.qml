import QtQuick
import "../theme" as Studio

Item {
    id: root
    objectName: "seirenDevicePreview"
    property var colors: []
    property bool previewReady: false
    readonly property int pixelCount: 64

    implicitWidth: 250
    implicitHeight: 250

    // Subtle ground shadow.
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 231
        width: 150
        height: 8
        radius: 4
        color: "#0A0D0B"
        opacity: 0.75
    }

    // Round desk stand, represented front-on.
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 218
        width: 150
        height: 14
        radius: 7
        color: "#242A26"
        border.width: 1
        border.color: "#3A443D"
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 209
        width: 48
        height: 14
        radius: 6
        color: "#303733"
        border.width: 1
        border.color: "#404A43"
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        y: 174
        width: 18
        height: 38
        radius: 5
        color: "#343B36"
    }

    // Main lower body.
    Rectangle {
        id: body
        anchors.horizontalCenter: parent.horizontalCenter
        y: 109
        width: 112
        height: 73
        radius: 14
        color: "#242925"
        border.width: 1
        border.color: "#3A443D"

        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: 9
            color: "#2C322E"
            opacity: 0.8
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            text: "RAZER"
            color: "#48554B"
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 9
            font.weight: Font.DemiBold
            font.letterSpacing: 2.2
        }
    }

    // Upper capsule / front grille.
    Rectangle {
        id: capsule
        anchors.horizontalCenter: parent.horizontalCenter
        y: 4
        width: 112
        height: 112
        radius: 15
        color: "#171B18"
        border.width: 1
        border.color: "#424C44"

        Rectangle {
            anchors.fill: parent
            anchors.margins: 7
            radius: 10
            color: "#101311"
            border.width: 1
            border.color: "#303832"

            // One cached SVG texture instead of hundreds of QML grille dots.
            Image {
                anchors.fill: parent
                anchors.margins: 6
                source: Qt.resolvedUrl("../assets/grille-pattern.svg")
                fillMode: Image.Stretch
                opacity: 0.72
                asynchronous: true
                cache: true
            }

            Rectangle {
                anchors.centerIn: parent
                width: 84
                height: 84
                radius: 7
                color: root.previewReady ? "#101A12" : "#101311"
                opacity: 0.96
            }

            Grid {
                id: matrix
                objectName: "deviceMatrix"
                anchors.centerIn: parent
                columns: 8
                rows: 8
                spacing: 1

                Repeater {
                    model: 64
                    Rectangle {
                        required property int index
                        width: 9
                        height: 9
                        radius: 0.7
                        color: root.colors && root.colors.length > index
                               ? root.colors[index] : "#141A16"
                        border.width: 1
                        border.color: color === "#000000" ? "#202721" : color
                        opacity: color === "#000000" ? 0.42 : 1.0
                    }
                }
            }
        }

        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: 5
            color: "#303731"
            opacity: 0.7
        }
    }
}
