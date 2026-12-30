import QtQuick

// Draw the icon identified by the key returned by backend.weather.condition.
Canvas {
    property string kind
    property int size: 32
    width: size
    height: size
    onKindChanged: requestPaint()
    onPaint: {
        let c = getContext("2d");
        c.reset();
        c.scale(width / 40, height / 40);
        c.lineWidth = 2.6;
        c.lineCap = "round";
        c.strokeStyle = "#f1f7ff";
        function line(x, y, a, b) {
            c.beginPath();
            c.moveTo(x, y);
            c.lineTo(a, b);
            c.stroke();
        }
        if (kind === "unknown")
            return;
        if (kind === "moon") {
            c.beginPath();
            c.arc(19, 20, 14, -1.55, 0.2, true);
            c.bezierCurveTo(20, 25, 15, 12, 19, 6);
            c.stroke();
            return;
        }
        if (kind === "sun" || kind === "partly") {
            c.strokeStyle = "#ffbf62";
            let x = kind === "sun" ? 20 : 26, y = kind === "sun" ? 20 : 12, r = kind === "sun" ? 9 : 6;
            c.beginPath();
            c.arc(x, y, r, 0, Math.PI * 2);
            c.stroke();
            for (let i = 0; i < 8; i++) {
                let a = Math.cos(i * Math.PI / 4), b = Math.sin(i * Math.PI / 4);
                line(x + a * (r + 4), y + b * (r + 4), x + a * (r + 6), y + b * (r + 6));
            }
            if (kind === "sun")
                return;
        }
        if (kind === "cloud" || kind === "partly")
            c.translate(0, 4);
        c.strokeStyle = "#f1f7ff";
        c.fillStyle = "#142234";
        c.beginPath();
        c.moveTo(10, 26);
        c.bezierCurveTo(0, 26, 0, 13, 9, 13);
        c.bezierCurveTo(12, 1, 29, 3, 30, 14);
        c.bezierCurveTo(40, 14, 39, 26, 30, 26);
        c.closePath();
        c.fill();
        c.stroke();
        c.strokeStyle = "#a6dcef";
        if (kind === "storm") {
            c.strokeStyle = "#ffbf62";
            line(22, 23, 17, 30);
            line(17, 30, 23, 30);
            line(23, 30, 18, 37);
        }
        if (kind === "fog") {
            line(8, 31, 32, 31);
            line(13, 36, 27, 36);
        }
        for (let x of [13, 20, 27]) {
            if (kind === "rain")
                line(x, 30, x - 3, x === 20 ? 38 : 35);
            if (kind === "snow") {
                line(x, 31, x + .4, 31);
                line(x - 3, 36, x - 2.6, 36);
            }
        }
    }
}
