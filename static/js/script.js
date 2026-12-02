async function updateAlerts() {
    try {
        const response = await fetch("/alerts");
        const alerts = await response.json();

        const container = document.getElementById("alerts");

        if (alerts.length === 0) {
            container.innerHTML = "<p>No rules triggered.</p>";
        } else {
            container.innerHTML = alerts.map(alert => `
                <div class="alert-item">
                    <strong>${alert.action}</strong>
                    <p>Rule: ${alert.rule_id} — ${alert.rule_name}</p>
                    <p>Direction: ${alert.direction} | Proximity: ${alert.proximity}</p>
                    <p>Movement: ${alert.movement}</p>
                </div>
            `).join("");
        }
    } catch (error) {
        console.error("Alert update error:", error);
    }
}

async function updateDetections() {
    try {
        const response = await fetch("/detections");
        const detections = await response.json();

        const container = document.getElementById("detections");

        if (detections.length === 0) {
            container.innerHTML = "<p>No target objects detected.</p>";
        } else {
            container.innerHTML = detections.map(detection => `
                <div class="detection-item">
                    <strong>${detection.object}</strong>
                    <p>Confidence: ${detection.confidence}</p>
                    <p>Direction: ${detection.direction} | Proximity: ${detection.proximity}</p>
                    <p>Movement: ${detection.movement}</p>
                    <p>Tracking ID: ${detection.track_id ?? "Unavailable"}</p>
                </div>
            `).join("");
        }
    } catch (error) {
        console.error("Detection update error:", error);
    }
}

setInterval(updateAlerts, 1000);
setInterval(updateDetections, 1000);

updateAlerts();
updateDetections();
