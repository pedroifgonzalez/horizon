import QtQuick
import Quickshell.Io

// Runs Python services from the plugin root and applies their JSON responses to the dashboard.
Item {
    id: root
    required property Dashboard dashboard
    required property bool opened
    required property string pluginDirectory
    property var report: ({})
    property double nextRefresh: 0
    readonly property int minute: 60000
    readonly property bool busy: update.running
    readonly property bool working: soccer.running

    component Worker: Process {
        workingDirectory: root.pluginDirectory
    }
    // Build an argument list. Worker resolves the Python package from pluginDirectory.
    function commandFor(service) {
        return ["python3", "-B", "-m", "backend." + service];
    }
    // Pass a city query or a serialized settings draft as a single process argument.
    function configure(action, arg) {
        preferences.command = commandFor("preferences").concat([action, arg]);
        preferences.running = true;
    }
    // Check football separately. A forced refresh bypasses the news deadline.
    function refresh(force) {
        if (!dashboard.finding)
            football("scores", "");
        if (force || Date.now() >= nextRefresh)
            update.running = true;
    }
    // Refresh immediately so changed topics and location replace the previous report.
    function settingsSaved() {
        nextRefresh = 0;
        update.running = true;
    }
    Worker {
        id: update
        command: root.commandFor("feed")
        onExited: (code, status) => {
            if (code !== 0)
                root.report = Object.assign({}, root.report, {
                    errors: ["refresh"]
                });
            // Measure the retry deadline from process exit, after all providers have finished.
            const delay = root.report.errors?.length ? 5 : (root.report.minutes || 30);
            root.nextRefresh = Date.now() + delay * root.minute;
        }
        stdout: SplitParser {
            onRead: data => {
                try {
                    // Both snapshots carry preferences. Fetch scores only on the transition to enabled.
                    const previous = root.report.preferences;
                    root.report = JSON.parse(data);
                    if (root.opened && root.report.preferences?.football && !previous?.football)
                        root.football("scores", "");
                } catch (error) {
                    console.warn(error);
                }
            }
        }
    }
    Timer {
        interval: root.minute
        running: root.opened
        repeat: true
        onTriggered: if (!dashboard.editing && Date.now() >= root.nextRefresh)
            update.running = true
    }
    // Serialize club operations because one worker handles both search and match responses.
    function football(action, arg) {
        if (!root.report.preferences?.football || soccer.running)
            return;
        dashboard.message = "";
        dashboard.results = [];
        soccer.action = action;
        soccer.command = root.commandFor("football").concat([action, arg]);
        soccer.running = true;
    }
    Timer {
        interval: 2 * root.minute
        repeat: true
        running: root.opened && !dashboard.finding
        onTriggered: root.football("scores", "")
    }
    Worker {
        id: soccer
        property string action
        stdout: SplitParser {
            onRead: data => {
                const value = JSON.parse(data);
                if (soccer.action === "search") {
                    dashboard.results = value.teams || [];
                    dashboard.message = value.error ? "Club search unavailable" : dashboard.results.length ? "Select a club to follow" : "No clubs found";
                } else {
                    dashboard.club = value.error ? {
                        text: "Football unavailable"
                    } : value;
                }
            }
        }
    }
    Worker {
        id: preferences
        stdout: SplitParser {
            onRead: data => {
                try {
                    dashboard.preferencesCard.answer(JSON.parse(data));
                } catch (e) {
                    dashboard.preferencesCard.answer({
                        error: "Invalid response"
                    });
                }
            }
        }
        onExited: (code, status) => {
            if (code !== 0)
                dashboard.preferencesCard.answer({
                    error: "Settings unavailable"
                });
        }
    }
}
