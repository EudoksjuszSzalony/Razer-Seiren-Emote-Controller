import QtQuick
import QtQuick.Controls
import "../theme" as Studio

Slider {
    id: root
    property real minimum: 0.0
    property real maximum: 1.0
    from: minimum
    to: maximum
    implicitHeight: 22
    background: Rectangle {
        x: root.leftPadding
        y: root.height / 2 - 2
        width: root.availableWidth
        height: 4
        radius: 2
        color: Studio.Theme.inactive
        Rectangle {
            width: root.visualPosition * parent.width
            height: 4
            radius: 2
            color: Studio.Theme.accent
        }
    }
    handle: Rectangle {
        x: root.leftPadding + root.visualPosition * (root.availableWidth - width)
        y: root.height / 2 - height / 2
        width: 12
        height: 12
        radius: 6
        color: Studio.Theme.primaryText
    }
}
