import QtQuick
import QtQuick.Controls
import "../theme" as Studio

Menu {
    id: control
    implicitWidth: 190
    padding: 5
    contentItem.clip: true
    focus: true
    margins: 8
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    font.family: Studio.Theme.fontFamily

    background: Rectangle {
        implicitWidth: 190
        color: Studio.Theme.navigation
        radius: 9
        border.color: Studio.Theme.border
        border.width: 1
    }
}
