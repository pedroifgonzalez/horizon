import QtQuick
import Quickshell
import "ui"

// The smoke script copies this entry point to a temporary plugin root so local imports match production.
ShellRoot {
    Dashboard {
        id: dashboardView
        width: 440
        height: 980
        report: service.report
        slideIn: false
    }
    Controller {
        id: service
        dashboard: dashboardView
        pluginDirectory: decodeURIComponent(Qt.resolvedUrl(".").toString().replace(/^file:\/\//, ""))
        opened: true
        Component.onCompleted: {
            console.log("Module directory", pluginDirectory)
            refresh(false)
        }
        onBusyChanged: {
            if (!busy) {
                console.log("Feed ready", !!report.preferences, report.topics, report.errors)
                Qt.quit()
            }
        }
    }
}
