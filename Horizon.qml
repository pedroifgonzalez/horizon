import QtQuick
import Quickshell.Hyprland
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons as Commons
import qs.Ui

BarWidget {
    id: root
    moduleName: "pedro.horizon"
    implicitWidth: vertical ? barSize : 32
    implicitHeight: vertical ? 32 : barSize
    property bool opened: false
    property var report: ({})
    property double lastUpdate: 0
    function open() {
        dashboard.today = new Date()
        opened = true
        if (!dashboard.finding) football("scores","")
        if (Date.now()-lastUpdate >= (report.minutes || 30)*60000) update.running = true
    }
    function close() { opened = false }
    Shuttle {
        anchors.centerIn: parent
        width: Math.min(18,root.barSize-2)
        height: width
        tint: Commons.Color.foreground
    }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.opened ? root.close() : root.open()
    }
    Process {
        id: update
        command: ["python3", "-B", Quickshell.env("HOME") + "/.config/omarchy/plugins/pedro.horizon/feed.py"]
        onExited: (code,status) => {
            if (code === 0) lastUpdate = root.report.errors?.length ? Date.now() - Math.max(0,(root.report.minutes || 30)-5)*60000 : Date.now()
            else root.report = Object.assign({}, root.report, {errors:["refresh"]})
        }
        stdout: SplitParser {
            onRead: data => { try { const next = JSON.parse(data)
                const prev = root.report.preferences
                root.report = next
                if (root.opened && next.preferences?.football && !prev?.football) root.football("scores","") } catch(e) { console.warn(e) } }
        }
    }
    Timer {
        id: refresh
        interval: 60000
        running: root.opened
        repeat: true
        onTriggered: if (!dashboard.editing && Date.now()-root.lastUpdate >= (root.report.minutes || 30)*60000) update.running = true
    }
    readonly property string helper: Quickshell.env("HOME") + "/.config/omarchy/plugins/pedro.horizon/local.py"
    function football(action, arg) {
        if (!root.report.preferences?.football || soccer.running) return
        dashboard.message = ""
        dashboard.results = []
        soccer.action = action
        soccer.command = ["python3", "-B", helper, action, arg]
        soccer.running = true
    }
    Timer { interval: 120000; repeat: true; running: root.opened && !dashboard.finding; onTriggered: root.football("scores","") }
    Process {
        id: soccer
        property string action
        stdout: SplitParser {
            onRead: data => {
                const value = JSON.parse(data)
                if (soccer.action === "search") {
                    dashboard.results = value.teams || []
                    dashboard.message = value.error ? "Club search unavailable" : dashboard.results.length ? "Select a club to follow" : "No clubs found"
                } else {
                    dashboard.club = value.error ? {text:"Football unavailable"} : value
                }
            }
        }
    }
    Process {
        id: preferences
        stdout: SplitParser {
            onRead: data => {
                try { dashboard.preferencesCard.answer(JSON.parse(data)) }
                catch(e) { dashboard.preferencesCard.answer({error:"Invalid response"}) }
            }
        }
        onExited: (code,status) => {
            if (code !== 0) dashboard.preferencesCard.answer({error:"Settings unavailable"})
        }
    }
    PanelWindow {
        id: win
        visible: root.opened
        anchors { right: true; top: true; bottom: true }
        implicitWidth: Math.min(screen.width, Math.max(420, Commons.Style.space(420)))
        color: "transparent"
        exclusionMode: ExclusionMode.Normal
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
        WlrLayershell.namespace: "horizon"
        HyprlandFocusGrab {
            id: grab
            windows: [win]
            active: root.opened
            onCleared: root.close()
        }
        Dashboard {
            id: dashboard
            working: soccer.running
            onRequest: (action,arg) => root.football(action,arg)
            anchors.fill: parent
            anchors.topMargin: Math.max(0, Commons.Style.gapsOut*2)
            anchors.bottomMargin: anchors.topMargin
            radius: Commons.Style.cornerRadius
            edge: Commons.Color.popups.border
            stroke: Math.max(1,Commons.Style.space(2))
            face: Commons.Style.font.family
            slideIn: root.opened
            focus: true
            accent: Commons.Color.accent
            ink: Commons.Color.popups.text
            base: Commons.Color.popups.background
            report: root.report
            busy: update.running
            onConfigure: (action,arg) => {
                preferences.command = ["python3", "-B", Quickshell.env("HOME") + "/.config/omarchy/plugins/pedro.horizon/preferences.py",action,arg]
                preferences.running = true
            }
            onSaved: { root.lastUpdate = 0; update.running = true }
            onDismiss: root.close()
            onReload: { update.running = true; if (!dashboard.finding) root.football("scores","") }
        }
    }
}
