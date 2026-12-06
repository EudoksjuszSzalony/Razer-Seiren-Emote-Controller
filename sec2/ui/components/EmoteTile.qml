import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

AbstractButton {
    id: control
    property string emoteName: ""
    property url emoteUrl: ""
    property string fileName: ""
    property bool isAnimated: false
    property int frameCount: -1
    property bool selected: false
    // Integer 8-pixel increments avoid the blurry half-pixel edges of
    // fractional image scaling. Tile size and thumbnail scale together.
    readonly property int previewSize: 8 * Math.max(1,
        Math.floor(Math.max(8, Math.min(width - 18, height - 46)) / 8))

    hoverEnabled: true
    ToolTip.visible: hovered && fileName !== ""
    ToolTip.text: fileName
    ToolTip.delay: 650
    background: Rectangle {
        radius: 9
        color: control.selected ? Studio.Theme.selected
             : control.hovered ? Studio.Theme.hover : Studio.Theme.surface
        border.width: control.selected ? 2 : 1
        border.color: control.selected ? Studio.Theme.accent : Studio.Theme.border
    }
    contentItem: ColumnLayout {
        spacing: 3
        Item { Layout.fillHeight: true }
        Image {
            Layout.alignment: Qt.AlignHCenter
            objectName: "pixelPreview"
            Layout.preferredWidth: control.previewSize
            Layout.preferredHeight: control.previewSize
            source: control.emoteUrl
            asynchronous: true
            cache: true
            smooth: false
            mipmap: false
            antialiasing: false
            fillMode: Image.PreserveAspectFit
            // Do not request a 64x64 decode. The provider gives us the native
            // 8x8 frame; the GPU performs nearest-neighbor enlargement.
        }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: 4
            Layout.rightMargin: 4
            text: control.emoteName
            color: Studio.Theme.primaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: control.width < 105 ? 10 : 12
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            maximumLineCount: 1
        }
        Text {
            Layout.fillWidth: true
            text: control.frameCount < 0 ? "Reading…"
                : control.frameCount === 0 ? "Unreadable"
                : control.frameCount === 1 ? "Static"
                : control.frameCount + " frames"
            color: control.frameCount > 1 ? Studio.Theme.accent : Studio.Theme.secondaryText
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 10
            horizontalAlignment: Text.AlignHCenter
        }
        Item { Layout.fillHeight: true }
    }
}
