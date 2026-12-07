import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme" as Studio

Rectangle {
    id: root
    property bool compact: false
    property string currentPage: "library"
    property string version: ""
    property bool stableBuild: false
    signal pageSelected(string page)

    implicitWidth: compact ? 72 : 202
    color: Studio.Theme.navigation

    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin: root.compact ? 11 : 18
        anchors.rightMargin: root.compact ? 11 : 12
        anchors.topMargin: 20
        anchors.bottomMargin: 12
        spacing: 4

        Column {
            Layout.fillWidth: true
            Layout.bottomMargin: 19
            spacing: 1
            Text {
                text: root.compact ? "SEC" : "SEIREN EMOTE"
                width: parent.width
                horizontalAlignment: root.compact ? Text.AlignHCenter : Text.AlignLeft
                color: Studio.Theme.accent
                font.family: Studio.Theme.fontFamily
                font.pixelSize: root.compact ? 20 : 18
                font.weight: Font.Bold
            }
            Text {
                visible: !root.compact
                text: "C O N T R O L L E R"
                color: Studio.Theme.secondaryText
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 8
            }
        }

        Text {
            visible: !root.compact
            text: "W O R K S P A C E"
            color: Studio.Theme.subdued
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 9
            Layout.bottomMargin: 8
        }
        NavItem {
            Layout.fillWidth: true
            compact: root.compact
            labelText: "Emote Library"
            iconName: "grid"
            selected: root.currentPage === "library"
            onClicked: root.pageSelected("library")
        }
        NavItem {
            Layout.fillWidth: true
            compact: root.compact
            labelText: "Streaming"
            iconName: "radio"
            selected: root.currentPage === "streaming"
            onClicked: root.pageSelected("streaming")
        }
        NavItem {
            Layout.fillWidth: true
            compact: root.compact
            labelText: "Devices"
            iconName: "devices"
            selected: root.currentPage === "devices"
            onClicked: root.pageSelected("devices")
        }

        Text {
            visible: !root.compact
            text: "M Y  D E V I C E S"
            color: Studio.Theme.subdued
            font.family: Studio.Theme.fontFamily
            font.pixelSize: 9
            Layout.topMargin: 20
            Layout.bottomMargin: 8
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: root.compact ? 48 : 60
            Layout.topMargin: root.compact ? 16 : 0
            radius: 7
            color: Studio.Theme.surface
            RowLayout {
                anchors.fill: parent
                anchors.margins: 9
                spacing: 7
                Item { visible: root.compact; Layout.fillWidth: true }
                Image {
                    source: Qt.resolvedUrl("../assets/icons/mic.svg")
                    sourceSize.width: 21
                    sourceSize.height: 21
                    Layout.preferredWidth: 21
                    Layout.preferredHeight: 21
                }
                Item { visible: root.compact; Layout.fillWidth: true }
                Column {
                    visible: !root.compact
                    Layout.fillWidth: true
                    spacing: 3
                    Text {
                        text: "Seiren Emote"
                        color: Studio.Theme.primaryText
                        font.family: Studio.Theme.fontFamily
                        font.pixelSize: 11
                    }
                    Text {
                        text: root.stableBuild ? "RGB LED matrix" : "UI preview mode"
                        color: Studio.Theme.secondaryText
                        font.family: Studio.Theme.fontFamily
                        font.pixelSize: 9
                    }
                }
            }
        }
        Item { Layout.fillHeight: true }
        NavItem {
            Layout.fillWidth: true
            compact: root.compact
            labelText: "Settings"
            iconName: "settings"
            selected: root.currentPage === "settings"
            onClicked: root.pageSelected("settings")
        }
        NavItem {
            Layout.fillWidth: true
            compact: root.compact
            labelText: "Help & Support"
            iconName: "help"
            selected: root.currentPage === "support"
            onClicked: root.pageSelected("support")
        }
        RowLayout {
            visible: !root.compact
            Layout.fillWidth: true
            Layout.topMargin: 13
            Text {
                text: "SEC " + root.version
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
            }
            Item { Layout.fillWidth: true }
            Text {
                text: root.stableBuild ? "Studio" : "Studio preview"
                color: Studio.Theme.subdued
                font.family: Studio.Theme.fontFamily
                font.pixelSize: 9
            }
        }
    }
}
