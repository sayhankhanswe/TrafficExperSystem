from flask import Flask, render_template, Response, jsonify
import cv2
from ultralytics import YOLO
from inference import evaluate_rules

app = Flask(__name__)

model = YOLO("yolov8n.pt")

TARGET_CLASSES = {
    0: "person",
    2: "car",
    5: "car",
    7: "car",
    11: "stop sign",
    **{i: "animal" for i in range(14, 24)},
    **{i: "obstacle" for i in (10, 13, 56, 58)}
}

previous_areas = {}

latest_alerts = []
latest_detections = []

def determine_direction(center_x, frame_width):
    position = center_x / frame_width

    if position < 0.33:
        return "Left"
    elif position > 0.66:
        return "Right"
    else:
        return "Center"

def determine_proximity(box_area, frame_area):
    ratio = box_area / frame_area

    if ratio > 0.25:
        return "Near"
    elif ratio > 0.08:
        return "Medium"
    else:
        return "Far"

def determine_movement(track_id, box_area):
    if track_id not in previous_areas:
        previous_areas[track_id] = box_area
        return "Unknown"

    previous_area = previous_areas[track_id]

    if previous_area <= 0:
        previous_areas[track_id] = box_area
        return "Unknown"

    change = (box_area - previous_area) / previous_area
    previous_areas[track_id] = box_area

    if change > 0.08:
        return "Approaching"
    elif change < -0.08:
        return "Moving Away"
    else:
        return "Stationary"

def generate_frames():
    global latest_alerts, latest_detections

    camera = cv2.VideoCapture(0, cv2.CAP_AVFOUNDATION)

    if not camera.isOpened():
        print("Unable to open camera.")
        return

    while True:
        success, frame = camera.read()

        if not success:
            break

        frame_height, frame_width = frame.shape[:2]
        frame_area = frame_height * frame_width

        detections = []

        results = model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            verbose=False
        )

        for result in results:
            if result.boxes is None:
                continue

            for box in result.boxes:

                class_id = int(box.cls[0])
                confidence = float(box.conf[0])

                if class_id not in TARGET_CLASSES:
                    continue

                track_id = int(box.id[0]) if box.id is not None else None

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                box_area = (x2 - x1) * (y2 - y1)
                center_x = (x1 + x2) / 2

                direction = determine_direction(center_x, frame_width)
                proximity = determine_proximity(box_area, frame_area)

                movement = (
                    determine_movement(track_id, box_area)
                    if track_id is not None
                    else "Unknown"
                )

                detection = {
                    "object": TARGET_CLASSES[class_id],
                    "confidence": round(confidence, 2),
                    "direction": direction,
                    "proximity": proximity,
                    "movement": movement,
                    "track_id": track_id
                }

                detections.append(detection)

                label = (
                    f"{detection['object']} | {direction} | "
                    f"{proximity} | {movement} | {confidence:.2f}"
                )

                cv2.rectangle(
                    frame, (x1, y1), (x2, y2), (0, 255, 0), 2
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2
                )

        latest_detections = detections
        latest_alerts = evaluate_rules(detections)

        frame = cv2.resize(frame, (960, 540))
        ret, buffer = cv2.imencode('.jpg', frame)

        if not ret:
            continue

        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

    camera.release()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route("/alerts")
def get_alerts():
    return jsonify(latest_alerts)

@app.route("/detections")
def get_detections():
    return jsonify(latest_detections)

if __name__ == "__main__":
    app.run(debug=False, threaded=True, use_reloader=False)
