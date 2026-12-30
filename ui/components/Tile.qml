import QtQuick

Rectangle {
    required property var dashboard
    radius: 6
    color: Qt.alpha(dashboard.ink, .055)
    border.color: Qt.alpha(dashboard.ink, .15)
}
