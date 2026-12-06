import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Button {
    id: control
    implicitWidth: 112
    implicitHeight: 38
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus

    contentItem: RowLayout {
        spacing: 7

        Image {
            source: Qt.resolvedUrl("../assets/icons/panel-preview.svg")
            sourceSize.width: 17
            sourceSize.height: 17
            Layout.preferredWidth: 17
            Layout.preferredHeight: 17
        }
        Text {
            text: "Preview"
            color: Studio.Theme.accent
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 12
            font.weight: Font.DemiBold
            Layout.fillWidth: true
        }
        Text {
            text: "›"
            color: Studio.Theme.primaryText
            font.pixelSize: 18
            font.weight: Font.DemiBold
        }
    }

    background: Rectangle {
        radius: 8
        color: control.down ? Studio.Theme.selected
             : control.hovered ? Studio.Theme.hover : Studio.Theme.surface
        border.color: control.hovered || control.activeFocus
                     ? Studio.Theme.accent : Studio.Theme.border
        border.width: 1
    }
    ToolTip.visible: control.hovered
    ToolTip.delay: 550
    ToolTip.text: "Open device preview"
}
