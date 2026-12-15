import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Button {
    id: control
    implicitWidth: 152
    implicitHeight: 44
    leftPadding: 9
    rightPadding: 10
    topPadding: 5
    bottomPadding: 5
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus

    contentItem: RowLayout {
        spacing: 9
        Rectangle {
            Layout.preferredWidth: 28
            Layout.preferredHeight: 28
            radius: 7
            color: "#28412D"
            border.width: 1
            border.color: "#3A6540"
            Image {
                anchors.centerIn: parent
                source: Qt.resolvedUrl("../assets/icons/panel-preview.svg")
                sourceSize.width: 18
                sourceSize.height: 18
                width: 18
                height: 18
                fillMode: Image.PreserveAspectFit
            }
        }
        ColumnLayout {
            spacing: 0
            Layout.fillWidth: true
            Text {
                text: "DEVICE"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 8
                font.weight: Font.DemiBold
                font.letterSpacing: 0.8
            }
            Text {
                text: "Preview"
                color: Studio.Theme.primaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 12
                font.weight: Font.DemiBold
            }
        }
        Image {
            source: Qt.resolvedUrl("../assets/icons/arrow-right.svg")
            sourceSize.width: 15
            sourceSize.height: 15
            Layout.preferredWidth: 15
            Layout.preferredHeight: 15
        }
    }

    background: Rectangle {
        radius: 9
        color: control.down ? "#29472F"
             : control.hovered ? "#263F2B" : "#1C2B21"
        border.width: 1
        border.color: control.hovered || control.activeFocus
                     ? Studio.Theme.accent : "#36503A"
    }

    ToolTip.visible: control.hovered
    ToolTip.delay: 600
    ToolTip.text: "Open device preview"
}
