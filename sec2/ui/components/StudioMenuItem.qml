import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

MenuItem {
    id: control
    implicitHeight: 38
    implicitWidth: 176
    width: parent ? parent.width : implicitWidth
    clip: true
    leftPadding: 12
    rightPadding: 12
    hoverEnabled: true
    font.family: Studio.Theme.fontFamily

    // The Basic style supplies its own checkable indicator. Keeping it would
    // draw a second tick on top of our content (seen in build 1.2.1-1).
    indicator: Item {
        objectName: "suppressedNativeMenuIndicator"
        visible: false
        implicitWidth: 0
        implicitHeight: 0
    }

    background: Rectangle {
        x: 0
        y: 0
        width: control.width
        height: control.height
        radius: 6
        color: control.enabled && (control.highlighted || control.hovered)
             ? Studio.Theme.hover
             : control.checked ? Studio.Theme.surface : "transparent"
    }

    contentItem: RowLayout {
        spacing: 10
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
        Image {
            objectName: "menuSelectedCheckmark"
            visible: control.checkable && control.checked
            source: Qt.resolvedUrl("../assets/icons/check.svg")
            sourceSize.width: 16
            sourceSize.height: 16
            Layout.preferredWidth: 16
            Layout.preferredHeight: 16
        }
    }
}
