import "../components"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

// Displays current conditions, today’s range and the three upcoming days in the selected city.
Tile {
    id: weatherCard
    required property var d
    dashboard: d
    width: parent.width
    height: 190
    color: "transparent"
    border.color: "transparent"
    property bool narrow: width < 470
    Image {
        anchors.right: parent.right
        width: parent.width * .45
        height: 118
        source: "../../assets/sky.svg"
        opacity: .20
    }
    Row {
        x: 13
        y: 23
        spacing: 6
        SkyIcon {
            kind: d.weather.icon || "unknown"
            size: weatherCard.narrow ? 36 : 46
        }
        LabelText {
            dashboard: d
            text: d.weather.temp || "—"
            color: d.ink
            font.bold: true
            font.pixelSize: weatherCard.narrow ? 24 : 30
        }
    }
    LabelText {
        dashboard: d
        x: 14
        y: 78
        color: "#c5d9ef"
        font.pixelSize: 13
        text: d.weather.desc || (d.busy ? "Loading…" : "Unavailable")
    }
    Column {
        x: Math.round(parent.width * .39)
        y: 17
        width: parent.width - x - 10
        spacing: 16
        LabelText {
            dashboard: d
            text: (d.report.city || "").toUpperCase() + "   ·   " + (d.weather.range || "—")
            font.letterSpacing: 1
            font.pixelSize: 13
            color: d.ink
            font.bold: true
        }
        Row {
            width: parent.width
            Repeater {
                model: [["FEELS LIKE", d.weather.feels], ["WIND", d.weather.wind], ["HUMIDITY", d.weather.humidity]]
                Column {
                    required property var modelData
                    width: parent.width / 3
                    spacing: 5
                    LabelText {
                        dashboard: d
                        text: modelData[0]
                        font.pixelSize: weatherCard.narrow ? 10 : 11
                        color: "#aec7e0"
                    }
                    LabelText {
                        dashboard: d
                        text: modelData[1] || "—"
                        font.pixelSize: weatherCard.narrow ? 12 : 14
                        color: d.ink
                        font.bold: true
                    }
                }
            }
        }
    }
    Rectangle {
        y: 113
        x: 10
        width: parent.width - 20
        height: 1
        color: "#43546a"
    }
    Row {
        y: 130
        width: parent.width - 12
        x: 6
        Repeater {
            model: d.weather.days || []
            Item {
                required property var modelData
                width: parent.width / 3
                height: 44
                Row {
                    anchors.centerIn: parent
                    spacing: 8
                    SkyIcon {
                        kind: modelData.icon
                        size: 31
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Column {
                        spacing: 4
                        LabelText {
                            dashboard: d
                            text: modelData.name.toUpperCase()
                            font.pixelSize: weatherCard.narrow ? 10 : 12
                            color: d.ink
                        }
                        Row {
                            spacing: 8
                            LabelText {
                                dashboard: d
                                text: modelData.high
                                color: d.ink
                                font.bold: true
                            }
                            LabelText {
                                dashboard: d
                                text: modelData.low
                                color: "#adc2db"
                            }
                        }
                    }
                }
            }
        }
    }
    LabelText {
        dashboard: d
        x: 16
        y: 140
        color: d.ink
        visible: !d.weather.days
        text: d.busy ? "Loading forecast…" : "Forecast unavailable"
    }
    Hit {
        onClicked: d.visit("https://open-meteo.com/")
    }
}
