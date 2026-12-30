import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Tile {
    id: card
    required property var d
    dashboard: d
    width: parent.width
    height: form.height + 28
    property var draft: ({})
    property var places: []
    property string message: ""
    property bool waiting: false
    signal execute(string action, string arg)

    function begin() {
        draft = Object.assign({}, d.report.preferences)
        interests.text = draft.interests.join(", ")
        minutes.text = String(draft.minutes)
        query.text = ""
        places = []
        message = ""
    }
    function answer(result) {
        waiting = false
        if (result.saved) {
            d.editing = false
            d.saved()
        } else {
            places = result.places || []
            message = result.error || (places.length ? "Select a location" : "No results. Try another spelling.")
        }
    }
    function search() {
        waiting = true
        message = "Searching…"
        places = []
        execute("search", query.text.trim())
    }
    component Caption: LabelText {
        dashboard: card.d
        width: parent.width
        wrapMode: Text.Wrap
        elide: Text.ElideNone
        font.pixelSize: 13
    }
    component Field: TextField {
        color: card.d.ink
        font.family: card.d.face
        font.pixelSize: 13
        placeholderTextColor: Qt.alpha(card.d.ink,.6)
        selectionColor: card.d.accent
        selectedTextColor: card.d.base
        background: Rectangle {
            radius: 5
            color: Qt.alpha(card.d.ink,.05)
            border.color: parent.activeFocus ? card.d.accent : Qt.alpha(card.d.ink,.2)
        }
    }
    component Chip: Rectangle {
        id: chip
        required property string label
        property bool selected: false
        signal chosen()
        implicitWidth: caption.implicitWidth+20
        implicitHeight: 32
        radius: 6
        opacity: enabled ? 1 : .45
        color: selected ? card.d.accent : Qt.alpha(card.d.ink,hit.containsMouse ? .16 : .08)
        LabelText {
            id: caption
            dashboard: card.d
            anchors.centerIn: parent
            width: parent.width-18
            horizontalAlignment: Text.AlignHCenter
            text: chip.label
            font.pixelSize: 13
            color: chip.selected ? card.d.base : card.d.ink
        }
        Hit { id: hit; onClicked: chip.chosen() }
    }
    Column {
        id: form
        x: 14; y: 14
        width: parent.width-28
        spacing: 10
        enabled: !card.waiting
        Caption { text: "Weather location"; color: card.d.accent; font.bold: true }
        RowLayout {
            width: parent.width
            LabelText { dashboard: card.d; Layout.fillWidth: true; text: card.draft.city || "Weather off" }
            Chip {
                label: "Remove"
                visible: !!card.draft.city
                onChosen: { card.draft = Object.assign({},card.draft,{city:""}); query.text=""; card.places=[]; card.message="" }
            }
        }
        RowLayout {
            width: parent.width
            Field {
                id: query
                Layout.fillWidth: true
                placeholderText: "Search city"
                maximumLength: 80
                onAccepted: if (find.enabled) card.search()
                onTextEdited: { card.places=[]; card.message="" }
            }
            Chip { id: find; label: "Find"; enabled: query.text.trim().length>=2; onChosen: card.search() }
        }
        Repeater {
            model: card.places
            delegate: Chip {
                required property var modelData
                width: form.width
                label: modelData.label
                onChosen: {
                    const p = modelData
                    card.draft = Object.assign({}, card.draft, {city:p.city,latitude:p.latitude,longitude:p.longitude,timezone:p.timezone})
                    card.places=[]
                    card.message=""
                    query.text=""
                }
            }
        }
        Caption { text: "News topics"; color: card.d.accent; font.bold: true }
        Flow {
            width: parent.width
            spacing: 6
            Repeater {
                model: ["Belgium","Tech","World","Sports","Design"]
                delegate: Chip {
                    required property string modelData
                    label: modelData
                    selected: (card.draft.sources || []).includes(modelData)
                    onChosen: {
                        const list = card.draft.sources
                        card.draft = Object.assign({},card.draft,{sources:selected ? list.filter(k=>k!==modelData) : list.concat([modelData])})
                    }
                }
            }
        }
        Caption { text: "Your interests · up to 8, separated by commas" }
        Field { id: interests; width: parent.width; maximumLength: 350; placeholderText: "Cycling, architecture, space" }
        RowLayout {
            width: parent.width
            LabelText { dashboard: card.d; Layout.fillWidth: true; text: "Refresh every (minutes)" }
            Field { id: minutes; Layout.preferredWidth: 68; maximumLength: 4; validator: IntValidator { bottom: 5; top: 1440 } }
        }
        Caption { text: "Optional integrations"; color: card.d.accent; font.bold: true }
        Flow {
            width: parent.width
            spacing: 6
            Chip { label: "Football"; selected: !!card.draft.football; onChosen: card.draft=Object.assign({},card.draft,{football:!selected}) }
        }
        Caption { opacity: .76; text: "City searches and forecasts use Open-Meteo. Custom interests use Google News. Club search and scores use ESPN." }
        Caption { visible: !!text; text: card.message; color: card.d.accent }
        Row {
            spacing: 8
            Chip {
                label: "Save changes"
                selected: true
                enabled: !card.d.busy
                onChosen: {
                    if (query.text.trim()) { card.message="Select a city or clear the search field."; return }
                    card.waiting=true
                    card.message="Saving…"
                    card.execute("save",JSON.stringify(Object.assign({}, card.draft, {
                        interests:interests.text.split(",").map(k=>k.trim()).filter(Boolean),
                        minutes:Number(minutes.text)
                    })))
                }
            }
            Chip { label: "Cancel"; onChosen: card.d.editing=false }
        }
    }
}
