import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

AbstractButton {
    id: control
    property string emoteName: ""
    property url emoteUrl: ""
    property bool isAnimated: false
    property bool selected: false

    hoverEnabled: true
    background: Rectangle {
        radius: 9
        color: control.selected ? Studio.Theme.selected
             : control.hovered ? Studio.Theme.hover : Studio.Theme.surface
        border.width: control.selected ? 2 : 1
        border.color: control.selected ? Studio.Theme.accent : Studio.Theme.border
    }
    contentItem: ColumnLayout {
        spacing: 1
        Item { Layout.fillHeight: true }
        Image {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Math.min(control.width - 22, control.height * 0.48)
            Layout.preferredHeight: Math.min(control.width - 22, control.height * 0.48)
            source: control.emoteUrl
            asynchronous: true
            cache: true
            smooth: false
            fillMode: Image.PreserveAspectFit
            sourceSize.width: 64
            sourceSize.height: 64
        }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: 4
            Layout.rightMargin: 4
            text: control.emoteName
            color: Studio.Theme.primaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 11
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            maximumLineCount: 1
        }
        Text {
            Layout.fillWidth: true
            text: control.isAnimated ? "Animated" : "Static"
            color: control.isAnimated ? Studio.Theme.accent : Studio.Theme.secondaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 9
            horizontalAlignment: Text.AlignHCenter
        }
        Item { Layout.fillHeight: true }
    }
}
