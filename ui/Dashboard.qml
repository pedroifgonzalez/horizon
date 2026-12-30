import "cards"
import "components"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

// Displays the current report and owns transient view state, including the selected tab and settings editor.
Rectangle {
    id: d
    readonly property var dashboardRoot: d
    property color accent: "#ffab32"
    property color ink: "#f7f8fa"
    property color base: "#101922"
    property var report: ({})
    property string pluginDirectory: ""
    property bool busy: false
    property string topic: "For you"
    property var weather: report.weather || ({})
    property var today: new Date()
    onReportChanged: if (!(report.topics || ["For you"]).includes(topic))
        topic = "For you"
    property var stories: report[topic] || []
    property bool finding: false
    property bool working: false
    property var club: ({})
    property var results: []
    property string message: ""
    // Football actions carry either a query, a serialized club or an empty argument.
    signal request(string action, string arg)
    signal dismiss
    signal reload
    signal saved
    // Settings requests use a separate worker so they can run during a club lookup.
    signal configure(string action, string arg)
    property alias preferencesCard: editor
    property bool editing: false
    onEditingChanged: {
        if (editing)
            editor.begin();
        scroll.contentY = 0;
    }
    // Open the selected link in the system browser and release panel focus.
    function visit(url) {
        Qt.openUrlExternally(url);
        dismiss();
    }
    Timer {
        interval: 60000
        repeat: true
        running: d.slideIn
        onTriggered: d.today = new Date()
    }
    Keys.onEscapePressed: dismiss()
    property color edge: accent
    property int stroke: 2
    property string face: "monospace"
    property bool slideIn: true
    radius: 7
    topRightRadius: 0
    bottomRightRadius: 0
    color: base
    Item {
        anchors.fill: parent
        clip: true
        Rectangle {
            width: parent.width + d.radius + d.stroke
            height: parent.height
            color: "transparent"
            radius: d.radius
            border.width: d.stroke
            border.color: d.edge
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: d.width < 500 ? 14 : 21
        spacing: 13
        RowLayout {
            spacing: 10
            Shuttle {
                tint: d.ink
            }
            LabelText {
                dashboard: d
                text: "Horizon"
                font.pixelSize: 14
                Layout.fillWidth: true
            }
            LabelText {
                dashboard: d
                text: d.editing ? "Back" : "Settings"
                color: d.accent
                Hit {
                    enabled: !!d.report.preferences && !editor.waiting
                    onClicked: d.editing = !d.editing
                }
            }
            LabelText {
                dashboard: d
                visible: !d.editing
                text: d.busy ? "Refreshing…" : "Refresh"
                font.pixelSize: 13
                color: refreshHit.containsMouse ? d.accent : d.ink
                Hit {
                    id: refreshHit
                    enabled: !d.busy
                    onClicked: d.reload()
                }
            }
        }
        LabelText {
            dashboard: d
            text: d.today.toLocaleDateString(Qt.locale("en_GB"), "dddd, d MMMM")
            opacity: .72
            font.pixelSize: 13
        }
        Flickable {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentHeight: d.editing ? editor.height : body.height
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {
                width: 4
            }
            PreferencesCard {
                id: editor
                d: dashboardRoot
                visible: d.editing
                width: scroll.width
                onExecute: (action, arg) => d.configure(action, arg)
            }
            Column {
                id: body
                visible: !d.editing
                width: scroll.width
                spacing: 14
                WeatherCard {
                    d: dashboardRoot
                    visible: !!dashboardRoot.report.preferences?.city
                }
                FootballCard {
                    d: dashboardRoot
                    visible: !!dashboardRoot.report.preferences?.football
                }
                Flow {
                    width: parent.width
                    spacing: 9
                    Repeater {
                        model: d.report.topics || ["For you"]
                        delegate: Item {
                            required property string modelData
                            width: Math.min(tab.implicitWidth + 6, body.width)
                            height: 31
                            LabelText {
                                id: tab
                                dashboard: d
                                width: parent.width - 6
                                x: 3
                                text: modelData
                                font.pixelSize: d.width < 520 ? 12 : 14
                                font.bold: d.topic === modelData
                                color: d.topic === modelData ? d.accent : d.ink
                            }
                            Rectangle {
                                anchors.bottom: parent.bottom
                                width: parent.width
                                height: 3
                                radius: 2
                                color: d.accent
                                visible: d.topic === modelData
                            }
                            Hit {
                                onClicked: d.topic = modelData
                            }
                        }
                    }
                }
                LabelText {
                    dashboard: d
                    visible: !d.stories.length
                    text: d.busy ? "Loading headlines…" : "No headlines. Choose topics in Settings or refresh."
                    width: parent.width
                    wrapMode: Text.Wrap
                }
                Grid {
                    id: news
                    width: parent.width
                    columns: 2
                    spacing: 12
                    Repeater {
                        model: d.stories
                        delegate: NewsCard {
                            d: dashboardRoot
                            pluginDirectory: dashboardRoot.pluginDirectory
                            width: (body.width - 12) / 2
                            // The grid and tile offsets share the scroll content coordinates. Prefetch within 80 pixels.
                            inView: dashboardRoot.slideIn && !dashboardRoot.editing && news.y + y < scroll.contentY + scroll.height + 80 && news.y + y + height > scroll.contentY - 80
                        }
                    }
                }
                LabelText {
                    dashboard: d
                    text: d.report.fx || ""
                    visible: !!text
                    color: d.accent
                }
                LabelText {
                    dashboard: d
                    text: (d.report.city ? "Weather · Open-Meteo     " : "") + "Rates · Frankfurter"
                    opacity: .7
                    font.pixelSize: 12
                }
            }
        }
        LabelText {
            dashboard: d
            Layout.fillWidth: true
            font.pixelSize: 12
            opacity: .8
            text: d.busy ? "Refreshing…" : (d.report.time || "Offline") + ((d.report.errors || []).length ? "   ·   Unavailable: " + d.report.errors.join(", ") : "")
            wrapMode: Text.Wrap
        }
    }
}
