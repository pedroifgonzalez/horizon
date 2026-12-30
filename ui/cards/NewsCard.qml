import "../components"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell.Io

// Displays one story. Load a bounded local preview near the viewport and fall back to text if unavailable.
Tile {
    id: card
    required property var d
    dashboard: d
    required property var modelData
    required property bool inView
    required property string pluginDirectory
    property string localImage: ""
    property bool imageAttempted: false
    property bool imageFinished: false
    readonly property bool textOnly: !modelData.image || (imageFinished && !localImage) || photo.status === Image.Error

    function loadPreview() {
        if (!inView || !modelData.image || imageAttempted)
            return;
        imageAttempted = true;
        preview.command = ["python3", "-B", "-m", "backend.images", "download", modelData.image];
        preview.running = true;
        previewDeadline.restart();
    }

    onInViewChanged: if (inView) loadPreview()
    Component.onCompleted: loadPreview()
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
            source: card.localImage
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
    Process {
        id: preview
        workingDirectory: card.pluginDirectory
        stdout: SplitParser {
            onRead: data => {
                try {
                    const result = JSON.parse(data);
                    if (result.url === card.modelData.image && result.path)
                        card.localImage = result.path;
                } catch (error) {
                    console.warn(error);
                }
            }
        }
        onExited: (code, status) => {
            card.imageFinished = true;
            previewDeadline.stop();
        }
    }
    Timer {
        id: previewDeadline
        interval: 7000
        repeat: false
        onTriggered: {
            card.imageFinished = true;
            preview.running = false;
        }
    }
}
