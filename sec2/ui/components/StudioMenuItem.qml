import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

MenuItem {
    id: control
    implicitHeight: 36
    implicitWidth: 176
    leftPadding: 12
    rightPadding: 10
    hoverEnabled: true
    font.family: Studio.Theme.fontFamily

    background: Rectangle {
        radius: 6
        color: control.enabled && (control.highlighted || control.hovered)
             ? Studio.Theme.hover : "transparent"
        Rectangle {
            visible: control.checked
            width: 3
            radius: 2
            color: Studio.Theme.accent
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
        }
    }

    contentItem: RowLayout {
        spacing: 8
        Text {
            text: control.text
            color: !control.enabled ? Studio.Theme.subdued
                 : control.checked ? Studio.Theme.accent : Studio.Theme.primaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 12
            font.weight: control.checked ? Font.DemiBold : Font.Normal
            Layout.fillWidth: true
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
        }
        Text {
            visible: control.checkable && control.checked
            text: "✓"
            color: Studio.Theme.accent
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 12
            font.weight: Font.Bold
        }
    }
}
