import QtQuick

// Draw the bar and panel icon at the requested size using the active theme tint.
Canvas {
    property color tint: "white"
    implicitWidth: 18
    implicitHeight: 18
    onTintChanged: requestPaint()
    onPaint: {
        const c = getContext("2d");
        c.reset();
        c.scale(width / 18, height / 18);
        c.fillStyle = tint;
        c.beginPath();
        c.moveTo(17, 1);
        c.quadraticCurveTo(10, 1, 6.6, 6.2);
        c.lineTo(3.9, 6.3);
        c.lineTo(0.8, 9.5);
        c.lineTo(5.2, 10.1);
        c.lineTo(7.9, 12.8);
        c.lineTo(8.5, 17.2);
        c.lineTo(11.7, 14.1);
        c.lineTo(11.8, 11.4);
        c.quadraticCurveTo(17, 8, 17, 1);
        c.fill();
        c.globalCompositeOperation = "destination-out";
        c.beginPath();
        c.arc(11.8, 6.2, 1.8, 0, Math.PI * 2);
        c.fill();
        c.globalCompositeOperation = "source-over";
        c.beginPath();
        c.moveTo(4.3, 11.8);
        c.quadraticCurveTo(1.7, 12.6, 1.3, 16.7);
        c.quadraticCurveTo(5.4, 16.3, 6.2, 13.7);
        c.fill();
    }
}
