import QtQuick

// Makes the entire parent a hoverable click target without changing its layout.
MouseArea {
    anchors.fill: parent
    cursorShape: Qt.PointingHandCursor
    hoverEnabled: true
}
