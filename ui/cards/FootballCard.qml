import "../components"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

// Presents a single favourite and forwards search, follow and clear requests through the dashboard.
Tile {
    required property var d
    dashboard: d
    width: parent.width
    height: clubs.height + 22
    Column {
        id: clubs
        width: parent.width - 28
        x: 14
        y: 11
        spacing: 6
        RowLayout {
            width: parent.width
            LabelText {
                dashboard: d
                Layout.fillWidth: true
                color: d.accent
                font.bold: true
                text: "⚽  " + (d.club.name || "Football")
            }
            LabelText {
                dashboard: d
                text: d.finding ? "Close" : "Find club  ›"
                Hit {
                    onClicked: {
                        d.finding = !d.finding;
                        if (d.finding)
                            query.forceActiveFocus();
                    }
                }
            }
        }
        LabelText {
            dashboard: d
            width: parent.width
            text: d.club.text || "Checking fixtures…"
            Hit {
                enabled: !!d.club.url
                onClicked: d.visit(d.club.url)
            }
        }
        LabelText {
            dashboard: d
            width: parent.width
            text: d.club.detail || ""
            visible: !!text
            opacity: .75
            font.pixelSize: 13
        }
        RowLayout {
            visible: d.finding
            width: parent.width
            TextField {
                id: query
                Layout.fillWidth: true
                maximumLength: 80
                placeholderText: "Club name"
                color: d.ink
                placeholderTextColor: Qt.alpha(d.ink, .65)
                background: Tile {
                    dashboard: d
                }
                onAccepted: if (go.enabled)
                    d.request("search", text.trim())
                Keys.onEscapePressed: d.dismiss()
            }
            LabelText {
                id: go
                dashboard: d
                text: d.working ? "Wait…" : "Search"
                enabled: !d.working && query.text.trim().length >= 2
                opacity: enabled ? 1 : .55
                color: d.accent
                Hit {
                    onClicked: d.request("search", query.text.trim())
                }
            }
        }
        LabelText {
            dashboard: d
            visible: d.finding && !!text
            text: d.message
            width: parent.width
        }
        Repeater {
            model: d.finding ? d.results : []
            LabelText {
                dashboard: d
                required property var modelData
                width: clubs.width
                height: 28
                text: "+  " + modelData.name + "  ·  " + modelData.leagueName
                color: select.containsMouse ? d.accent : d.ink
                Hit {
                    id: select
                    enabled: !d.working
                    onClicked: {
                        d.request("follow", JSON.stringify(modelData));
                        d.finding = false;
                    }
                }
            }
        }
        LabelText {
            dashboard: d
            visible: d.finding && !!d.club.name
            text: "Unfollow " + (d.club.name || "")
            color: d.accent
            Hit {
                enabled: !d.working
                onClicked: {
                    d.request("clear", "");
                    d.finding = false;
                }
            }
        }
    }
}
