import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

CheckBox {
    id: control
    property string title: ""
    property string detail: ""
    implicitHeight: Math.max(68, contentItem.implicitHeight + 24)
    padding: 14
    background: Rectangle { color: Studio.Theme.surface; radius: 8; border.color: Studio.Theme.border }
    indicator: Rectangle {
        x: control.width - width - 14
        anchors.verticalCenter: parent.verticalCenter
        width: 36; height: 20; radius: 10
        color: control.checked ? Studio.Theme.accent : Studio.Theme.inactive
        Rectangle {
            x: control.checked ? 18 : 2; y: 2
            width: 16; height: 16; radius: 8
            color: Studio.Theme.primaryText
        }
    }
    contentItem: ColumnLayout {
        spacing: 5
        Text { text: control.title; color: Studio.Theme.primaryText; font.bold: true; Layout.fillWidth: true; Layout.rightMargin: 50; wrapMode: Text.WordWrap }
        Text { text: control.detail; color: Studio.Theme.secondaryText; Layout.fillWidth: true; Layout.rightMargin: 50; wrapMode: Text.WordWrap; font.pixelSize: 11 }
    }
}
