import QtQuick
import "../theme" as Studio

Item {
    id: root
    property real value: 0.0
    property real minimum: 0.0
    property real maximum: 1.0

    implicitHeight: 16

    readonly property real fraction: maximum <= minimum ? 0
        : Math.max(0, Math.min(1, (value - minimum) / (maximum - minimum)))

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        height: 4
        radius: 2
        color: Studio.Theme.inactive

        Rectangle {
            width: parent.width * root.fraction
            height: parent.height
            radius: parent.radius
            color: Studio.Theme.accent
        }
    }

    Rectangle {
        width: 12
        height: 12
        radius: 6
        x: Math.max(0, Math.min(root.width - width,
            root.fraction * root.width - width / 2))
        anchors.verticalCenter: parent.verticalCenter
        color: Studio.Theme.primaryText
        border.width: 2
        border.color: Studio.Theme.background
    }
}
