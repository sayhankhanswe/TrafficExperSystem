import json
from audio import speak

with open("rules.json", "r") as file:
    knowledge_base = json.load(file)

last_spoken_alerts = set()

def evaluate_rules(detections):
    alerts = []

    for detection in detections:
        for rule in knowledge_base["rules"]:
            if detection["object"] != rule["object"]:
                continue

            if detection["direction"] not in rule.get("direction", ["Left", "Center", "Right"]):
                continue

            if detection["proximity"] not in rule["proximity"]:
                continue

            if detection["movement"] not in rule.get("movement", ["Unknown", "Stationary", "Approaching", "Moving Away"]):
                continue

            alerts.append({
                "rule_id": rule["id"],
                "rule_name": rule["name"],
                "object": detection["object"],
                "direction": detection["direction"],
                "proximity": detection["proximity"],
                "movement": detection.get("movement", "Unknown"),
                "track_id": detection.get("track_id"),
                "action": rule["action"],
                "priority": rule["priority"]
            })

    alerts.sort(key=lambda alert: alert["priority"], reverse=True)

    current_alert_keys = {
        (alert["rule_id"], alert["track_id"])
        for alert in alerts
    }

    new_alerts = [
        alert for alert in alerts
        if (alert["rule_id"], alert["track_id"]) not in last_spoken_alerts
    ]

    for alert in new_alerts:
        speak(alert["action"])

    last_spoken_alerts.clear()
    last_spoken_alerts.update(current_alert_keys)

    return alerts
