import argparse
import os
import platform
import time
from collections import deque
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

# Recent box sizes for each tracked object: track_id -> deque of (time, area).
movement_history = {}

# Movement is judged by comparing an object's box size now with its size
# about MOVEMENT_WINDOW seconds ago. A change bigger than MOVEMENT_THRESHOLD
# (as a fraction, so 0.10 = 10%) counts as approaching or moving away.
MOVEMENT_WINDOW = 1.0
MOVEMENT_THRESHOLD = 0.10
# Forget objects that haven't been seen for this many seconds.
TRACK_TIMEOUT = 5.0

# Input source settings. These are set from the command line at startup.
# VIDEO_PATH = None means "use the live webcam".
VIDEO_PATH = None
CAMERA_INDEX = 0
LOOP_VIDEO = True
# When True, video files play at real-time speed by skipping frames that
# detection can't keep up with (like a live webcam). When False, every
# frame is processed, so playback slows down to the detection speed.
REALTIME_VIDEO = True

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

def average_area(samples):
    return sum(area for _, area in samples) / len(samples)

def determine_movement(track_id, box_area, now):
    history = movement_history.setdefault(track_id, deque())
    history.append((now, box_area))

    # Keep only a little more history than we need.
    while history and now - history[0][0] > MOVEMENT_WINDOW * 1.5:
        history.popleft()

    samples = list(history)

    # Find the newest sample that is at least MOVEMENT_WINDOW old.
    past_index = None
    for i, (t, _) in enumerate(samples):
        if now - t >= MOVEMENT_WINDOW:
            past_index = i
        else:
            break

    if past_index is None:
        return "Unknown"

    # Average a few samples at each end so jittery boxes don't cause
    # false readings.
    recent = average_area(samples[-3:])
    past = average_area(samples[max(0, past_index - 2):past_index + 1])

    if past <= 0:
        return "Unknown"

    change = (recent - past) / past

    if change > MOVEMENT_THRESHOLD:
        return "Approaching"
    elif change < -MOVEMENT_THRESHOLD:
        return "Moving Away"
    else:
        return "Stationary"

def forget_old_tracks(now):
    for track_id in list(movement_history):
        history = movement_history[track_id]
        if not history or now - history[-1][0] > TRACK_TIMEOUT:
            del movement_history[track_id]

def open_camera(index=0):
    # Pick the camera backend that works best on each operating system.
    system = platform.system()

    if system == "Darwin":
        camera = cv2.VideoCapture(index, cv2.CAP_AVFOUNDATION)
    elif system == "Windows":
        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    else:
        camera = cv2.VideoCapture(index)

    # Fall back to OpenCV's default backend if the preferred one fails.
    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(index)

    return camera

def generate_frames():
    global latest_alerts, latest_detections

    if VIDEO_PATH:
        camera = cv2.VideoCapture(VIDEO_PATH)
        source_name = f"video file {VIDEO_PATH}"
    else:
        camera = open_camera(CAMERA_INDEX)
        source_name = f"camera {CAMERA_INDEX}"

    if not camera.isOpened():
        print(f"Unable to open {source_name}.")
        return

    # For video files, keep a clock so playback matches the video's real
    # speed: wait when we're ahead, skip frames when detection falls behind.
    fps = 0
    if VIDEO_PATH:
        fps = camera.get(cv2.CAP_PROP_FPS) or 0

    clock_start = time.time()
    frames_used = 0

    def restart_video():
        nonlocal clock_start, frames_used
        # Start the video again and forget old movement history so the
        # first frames aren't misjudged.
        camera.set(cv2.CAP_PROP_POS_FRAMES, 0)
        movement_history.clear()
        clock_start = time.time()
        frames_used = 0

    while True:
        if fps > 0 and REALTIME_VIDEO:
            # Skip frames we've fallen behind on.
            target = int((time.time() - clock_start) * fps)
            while frames_used < target - 1:
                if not camera.grab():
                    break
                frames_used += 1

        success, frame = camera.read()

        if not success and VIDEO_PATH and LOOP_VIDEO:
            restart_video()
            success, frame = camera.read()

        if not success:
            break

        frames_used += 1

        # Time of this frame: position in the video for video files,
        # the real clock for a live camera.
        now = frames_used / fps if fps > 0 else time.time()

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
                    determine_movement(track_id, box_area, now)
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

        forget_old_tracks(now)

        latest_detections = detections
        latest_alerts = evaluate_rules(detections)

        frame = cv2.resize(frame, (960, 540))
        ret, buffer = cv2.imencode('.jpg', frame)

        if not ret:
            continue

        frame_bytes = buffer.tobytes()

        if fps > 0:
            # Don't play faster than the video's real speed.
            remaining = frames_used / fps - (time.time() - clock_start)
            if remaining > 0:
                time.sleep(remaining)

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

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run the Multimedia Expert System dashboard."
    )
    parser.add_argument(
        "--video",
        help="Path to a video file to use instead of the webcam."
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Webcam number to use (default 0). Ignored when --video is set."
    )
    parser.add_argument(
        "--no-loop",
        action="store_true",
        help="Stop at the end of the video instead of starting it again."
    )
    parser.add_argument(
        "--every-frame",
        action="store_true",
        help="Run detection on every video frame, even if playback slows down."
    )
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()

    if args.video:
        video_path = os.path.abspath(args.video)
        if not os.path.isfile(video_path):
            raise SystemExit(f"Video file not found: {video_path}")
        VIDEO_PATH = video_path
        print(f"Using video file: {VIDEO_PATH}")
    else:
        print(f"Using camera {args.camera}")

    CAMERA_INDEX = args.camera
    LOOP_VIDEO = not args.no_loop
    REALTIME_VIDEO = not args.every_frame

    app.run(debug=False, threaded=True, use_reloader=False)
