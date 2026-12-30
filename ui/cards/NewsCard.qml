import "../components"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

// Displays one story. Load the remote cover only near the viewport and fall back to text if unavailable.
Tile {
    required property var d
    dashboard: d
    required property var modelData
    required property bool inView
    readonly property bool textOnly: !modelData.image || photo.status === Image.Error
    height: (width - 10) * .52 + 114
    border.color: hover.containsMouse ? d.accent : Qt.alpha(d.ink, .15)
    Rectangle {
        id: cover
        x: 5
        y: 5
        width: parent.width - 10
        height: textOnly ? 0 : width * .52
        visible: !textOnly
        color: Qt.alpha(d.ink, .055)
        radius: 5
        Shuttle {
            anchors.centerIn: parent
            tint: d.ink
            visible: photo.status !== Image.Ready
        }
        Image {
            id: photo
            anchors.fill: parent
            fillMode: Image.PreserveAspectCrop
            clip: true
            sourceSize.width: 540
            asynchronous: true
            source: inView ? (modelData.image || "") : ""
        }
    }
    Column {
        x: 12
        y: cover.height + 14
        width: parent.width - 24
        spacing: 5
        LabelText {
            dashboard: d
            text: modelData.topic.toUpperCase() + "   ↗"
            font.pixelSize: 12
            color: d.accent
        }
        LabelText {
            dashboard: d
            width: parent.width
            text: modelData.title
            font.bold: true
            font.pixelSize: textOnly ? 16 : 14
            wrapMode: Text.Wrap
            maximumLineCount: textOnly ? 7 : 3
        }
    }
    Hit {
        id: hover
        onClicked: d.visit(modelData.url)
    }
}
