import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

AbstractButton {
    id: control
    property string labelText: ""
    property string iconName: "grid"
    property bool compact: false
    property bool selected: false
    implicitHeight: 40
    implicitWidth: compact ? 48 : 175
    hoverEnabled: true
    clip: true
    leftPadding: control.compact ? 0 : 12
    rightPadding: control.compact ? 0 : 8

    background: Rectangle {
        width: control.width
        height: control.height
        radius: 7
        color: control.selected ? Studio.Theme.selected
             : control.hovered ? Studio.Theme.hover : "transparent"
        Rectangle {
            visible: control.selected
            color: Studio.Theme.accent
            width: 3
            radius: 2
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
        }
    }
    contentItem: RowLayout {
        spacing: 10
        Item { Layout.fillWidth: control.compact; Layout.preferredWidth: 0; visible: control.compact }
        Image {
            source: Qt.resolvedUrl("../assets/icons/" + control.iconName + ".svg")
            sourceSize.width: 19
            sourceSize.height: 19
            Layout.preferredWidth: 19
            Layout.preferredHeight: 19
            opacity: control.enabled ? 1 : 0.4
        }
        Text {
            visible: !control.compact
            Layout.fillWidth: true
            text: control.labelText
            color: control.selected ? Studio.Theme.accent : Studio.Theme.primaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 12
            font.weight: control.selected ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
        }
        Item { Layout.fillWidth: control.compact; Layout.preferredWidth: control.compact ? 0 : 4 }
    }
    ToolTip.visible: control.compact && control.hovered
    ToolTip.text: control.labelText
    ToolTip.delay: 650
}
