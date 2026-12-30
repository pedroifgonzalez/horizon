import QtQuick

// Use plain text for publisher content so Qt does not interpret headlines as markup.
Text {
    required property var dashboard
    color: dashboard.ink
    textFormat: Text.PlainText
    font.pixelSize: 14
    font.family: dashboard.face
    elide: Text.ElideRight
}
