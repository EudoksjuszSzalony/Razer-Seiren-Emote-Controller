import QtQuick
import QtQuick.Controls
import "../theme" as Studio

Button {
    id: control
    property url glyph: ""
    property string hint: ""
    property bool subtle: false

    implicitHeight: 34
    implicitWidth: 34
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus

    contentItem: Image {
        source: control.glyph
        sourceSize.width: 19
        sourceSize.height: 19
        width: 19
        height: 19
        fillMode: Image.PreserveAspectFit
        horizontalAlignment: Image.AlignHCenter
        verticalAlignment: Image.AlignVCenter
        opacity: control.enabled ? 1 : 0.4
    }

    background: Rectangle {
        radius: 7
        color: control.down ? Studio.Theme.selected
             : control.hovered ? Studio.Theme.hover
             : control.subtle ? "transparent" : Studio.Theme.surface
        border.color: control.hovered || control.activeFocus
                     ? Studio.Theme.accent : Studio.Theme.border
        border.width: 1
    }

    ToolTip.visible: control.hovered && control.hint.length > 0
    ToolTip.delay: 550
    ToolTip.text: control.hint
}
