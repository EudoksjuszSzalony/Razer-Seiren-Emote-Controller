import QtQuick
import QtQuick.Controls
import "../theme" as Studio

Button {
    id: control
    property bool accent: false
    property bool subdued: false

    implicitHeight: 34
    implicitWidth: Math.max(72, contentItem.implicitWidth + 26)
    hoverEnabled: true
    font.family: Studio.Theme.fontFamily

    contentItem: Text {
        text: control.text
        font.family: Studio.Theme.fontFamily
        font.pixelSize: 12
        font.weight: Font.DemiBold
        color: control.accent ? Studio.Theme.background : Studio.Theme.primaryText
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: 7
        color: !control.enabled ? Studio.Theme.inactive
             : control.accent ? (control.down ? "#35AE27" : Studio.Theme.accent)
             : control.hovered ? Studio.Theme.hover
             : control.subdued ? "transparent" : Studio.Theme.surface
        border.width: control.accent ? 0 : 1
        border.color: Studio.Theme.border
    }
}
