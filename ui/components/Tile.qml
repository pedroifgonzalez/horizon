import QtQuick

// Shared card surface. Its border and fill follow the dashboard palette.
Rectangle {
    required property var dashboard
    radius: 6
    color: Qt.alpha(dashboard.ink, .055)
    border.color: Qt.alpha(dashboard.ink, .15)
}
