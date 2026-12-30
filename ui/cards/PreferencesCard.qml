import "../components"
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Edits a draft of the active preferences. Only a successful save triggers a new report.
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

    readonly property var categories: ["Belgium", "Tech", "World", "Sports", "Design"]
    readonly property var suggestions: ["Artificial intelligence", "Linux", "Science", "Space", "Business", "Travel", "Photography", "Architecture", "Gaming", "Music", "Cinema", "Cycling", "Football", "Formula 1", "Climate", "Food"]
    readonly property var chosenTopics: draft.interests || []
    property string interestError: ""

    // Validate the entire comma-separated batch before replacing the draft. Return false on rejection.
    function addTopics(text) {
        const list = chosenTopics.slice();
        const names = text.split(",").map(t => t.trim().replace(/\s+/g, " ")).filter(Boolean);
        if (!names.length) {
            interestError = "Enter an interest first.";
            return false;
        }
        for (const name of names) {
            const key = name.toLowerCase();
            if (categories.concat(["For you"]).some(t => t.toLowerCase() === key)) {
                interestError = "“" + name + "” is already a built-in topic.";
                return false;
            }
            if (name.length > 42) {
                interestError = "Use up to 42 characters per interest.";
                return false;
            }
            if (!list.some(t => t.toLowerCase() === key))
                list.push(name);
        }
        if (list.length > 8) {
            interestError = "Remove an interest before adding another. The limit is eight.";
            return false;
        }
        draft = Object.assign({}, draft, {
            interests: list
        });
        interestError = "";
        return true;
    }
    // Keep rejected input in the editor so the user can correct it.
    function addTyped() {
        if (!addTopics(interests.text))
            return false;
        interests.text = "";
        return true;
    }
    // Assign a new list so the selected chips and suggestions update together.
    function removeTopic(name) {
        draft = Object.assign({}, draft, {
            interests: chosenTopics.filter(t => t !== name)
        });
        interestError = "";
    }

    // Start a fresh editing session from the last report and discard unsaved fields.
    function begin() {
        draft = Object.assign({}, d.report.preferences);
        interests.text = "";
        interestError = "";
        minutes.text = String(draft.minutes);
        query.text = "";
        places = [];
        message = "";
    }
    // Close on a confirmed save. Search results and errors leave the editor open.
    function answer(result) {
        waiting = false;
        if (result.saved) {
            d.editing = false;
            d.saved();
        } else {
            places = result.places || [];
            message = result.error || (places.length ? "Select a location" : "No results. Try another spelling.");
        }
    }
    // Request candidate cities without changing the saved forecast location.
    function search() {
        waiting = true;
        message = "Searching…";
        places = [];
        execute("search", query.text.trim());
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
        placeholderTextColor: Qt.alpha(card.d.ink, .6)
        selectionColor: card.d.accent
        selectedTextColor: card.d.base
        background: Rectangle {
            radius: 5
            color: Qt.alpha(card.d.ink, .05)
            border.color: parent.activeFocus ? card.d.accent : Qt.alpha(card.d.ink, .2)
        }
    }
    component Chip: Rectangle {
        id: chip
        required property string label
        property bool selected: false
        signal chosen
        implicitWidth: caption.implicitWidth + 20
        implicitHeight: 32
        radius: 6
        opacity: enabled ? 1 : .45
        color: selected ? card.d.accent : Qt.alpha(card.d.ink, hit.containsMouse ? .16 : .08)
        LabelText {
            id: caption
            dashboard: card.d
            anchors.centerIn: parent
            width: parent.width - 18
            horizontalAlignment: Text.AlignHCenter
            text: chip.label
            font.pixelSize: 13
            color: chip.selected ? card.d.base : card.d.ink
        }
        Hit {
            id: hit
            onClicked: chip.chosen()
        }
    }
    Column {
        id: form
        x: 14
        y: 14
        width: parent.width - 28
        spacing: 10
        enabled: !card.waiting
        Caption {
            text: "Weather location"
            color: card.d.accent
            font.bold: true
        }
        RowLayout {
            width: parent.width
            LabelText {
                dashboard: card.d
                Layout.fillWidth: true
                text: card.draft.city || "Weather off"
            }
            Chip {
                label: "Remove"
                visible: !!card.draft.city
                onChosen: {
                    card.draft = Object.assign({}, card.draft, {
                        city: ""
                    });
                    query.text = "";
                    card.places = [];
                    card.message = "";
                }
            }
        }
        RowLayout {
            width: parent.width
            Field {
                id: query
                Layout.fillWidth: true
                placeholderText: "Search city"
                maximumLength: 80
                onAccepted: if (find.enabled)
                    card.search()
                onTextEdited: {
                    card.places = [];
                    card.message = "";
                }
            }
            Chip {
                id: find
                label: "Find"
                enabled: query.text.trim().length >= 2
                onChosen: card.search()
            }
        }
        Repeater {
            model: card.places
            delegate: Chip {
                required property var modelData
                width: form.width
                label: modelData.label
                onChosen: {
                    const p = modelData;
                    card.draft = Object.assign({}, card.draft, {
                        city: p.city,
                        latitude: p.latitude,
                        longitude: p.longitude,
                        timezone: p.timezone
                    });
                    card.places = [];
                    card.message = "";
                    query.text = "";
                }
            }
        }
        Caption {
            text: "News topics"
            color: card.d.accent
            font.bold: true
        }
        Flow {
            width: parent.width
            spacing: 6
            Repeater {
                model: card.categories
                delegate: Chip {
                    required property string modelData
                    label: modelData
                    selected: (card.draft.sources || []).includes(modelData)
                    onChosen: {
                        const list = card.draft.sources;
                        card.draft = Object.assign({}, card.draft, {
                            sources: selected ? list.filter(k => k !== modelData) : list.concat([modelData])
                        });
                    }
                }
            }
        }
        Caption {
            text: "Your interests · " + card.chosenTopics.length + "/8"
            color: card.d.accent
            font.bold: true
        }
        Flow {
            width: parent.width
            visible: card.chosenTopics.length > 0
            spacing: 6
            Repeater {
                model: card.chosenTopics
                delegate: Chip {
                    required property string modelData
                    width: Math.min(implicitWidth, form.width)
                    label: "×  " + modelData
                    selected: true
                    onChosen: card.removeTopic(modelData)
                }
            }
        }
        RowLayout {
            width: parent.width
            Field {
                id: interests
                Layout.fillWidth: true
                maximumLength: 350
                placeholderText: "Add a topic or a comma-separated list"
                onTextEdited: card.interestError = ""
                onAccepted: card.addTyped()
            }
            Chip {
                label: "Add"
                enabled: !!interests.text.trim()
                onChosen: card.addTyped()
            }
        }
        Caption {
            text: card.interestError
            visible: !!text
            color: card.d.accent
        }
        Caption {
            text: "Suggestions"
            opacity: .8
        }
        Flow {
            width: parent.width
            spacing: 6
            Repeater {
                model: card.suggestions
                delegate: Chip {
                    required property string modelData
                    label: modelData
                    visible: !card.chosenTopics.some(t => t.toLowerCase() === modelData.toLowerCase())
                    enabled: card.chosenTopics.length < 8
                    onChosen: card.addTopics(modelData)
                }
            }
        }
        RowLayout {
            width: parent.width
            LabelText {
                dashboard: card.d
                Layout.fillWidth: true
                text: "Refresh every (minutes)"
            }
            Field {
                id: minutes
                Layout.preferredWidth: 68
                maximumLength: 4
                validator: IntValidator {
                    bottom: 5
                    top: 1440
                }
            }
        }
        Caption {
            text: "Optional integrations"
            color: card.d.accent
            font.bold: true
        }
        Flow {
            width: parent.width
            spacing: 6
            Chip {
                label: "Football"
                selected: !!card.draft.football
                onChosen: card.draft = Object.assign({}, card.draft, {
                    football: !selected
                })
            }
        }
        Caption {
            opacity: .76
            text: "City searches and forecasts use Open-Meteo. Custom interests use Google News. Club search and scores use ESPN."
        }
        Caption {
            visible: !!text
            text: card.message
            color: card.d.accent
        }
        Row {
            spacing: 8
            Chip {
                label: "Save changes"
                selected: true
                enabled: !card.d.busy
                onChosen: {
                    if (query.text.trim()) {
                        card.message = "Select a city or clear the search field.";
                        return;
                    }
                    if (interests.text.trim() && !card.addTyped())
                        return;
                    card.waiting = true;
                    card.message = "Saving…";
                    card.execute("save", JSON.stringify(Object.assign({}, card.draft, {
                        minutes: Number(minutes.text)
                    })));
                }
            }
            Chip {
                label: "Cancel"
                onChosen: card.d.editing = false
            }
        }
    }
}
