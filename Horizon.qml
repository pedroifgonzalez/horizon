import QtQuick
import Quickshell.Hyprland
import Quickshell
import "ui"
import "ui/components"
import Quickshell.Wayland
import qs.Commons as Commons
import qs.Ui

// Omarchy bar entry point. Owns the panel window and focus grab, and routes dashboard signals to the controller.
BarWidget {
    id: root
    moduleName: "horizon.briefing"
    implicitWidth: vertical ? barSize : 32
    implicitHeight: vertical ? 32 : barSize
    property bool opened: false
    // Update the displayed date and check freshness when the panel becomes visible.
    function open() {
        horizonDashboard.today = new Date();
        opened = true;
        controller.refresh(false);
    }
    // Hide the panel while retaining the report and selected topic for the next opening.
    function close() {
        opened = false;
    }
    Shuttle {
        anchors.centerIn: parent
        width: Math.min(18, root.barSize - 2)
        height: width
        tint: Commons.Color.foreground
    }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.opened ? root.close() : root.open()
    }
    Controller {
        id: controller
        dashboard: horizonDashboard
        opened: root.opened
        pluginDirectory: decodeURIComponent(Qt.resolvedUrl(".").toString().replace(/^file:\/\//, ""))
    }
    PanelWindow {
        id: win
        visible: root.opened
        anchors {
            right: true
            top: true
            bottom: true
        }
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
            id: horizonDashboard
            working: controller.working
            pluginDirectory: controller.pluginDirectory
            onRequest: (action, arg) => controller.football(action, arg)
            anchors.fill: parent
            anchors.topMargin: Math.max(0, Commons.Style.gapsOut * 2)
            anchors.bottomMargin: anchors.topMargin
            radius: Commons.Style.cornerRadius
            edge: Commons.Color.popups.border
            stroke: Math.max(1, Commons.Style.space(2))
            face: Commons.Style.font.family
            slideIn: root.opened
            focus: true
            accent: Commons.Color.accent
            ink: Commons.Color.popups.text
            base: Commons.Color.popups.background
            report: controller.report
            busy: controller.busy
            onConfigure: (action, arg) => controller.configure(action, arg)
            onSaved: controller.settingsSaved()
            onDismiss: root.close()
            onReload: controller.refresh(true)
        }
    }
}
