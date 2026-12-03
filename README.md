## Before Making Changes to the project

Make sure to save screenshots, or recordings every time you make a visually noticable change, so that we can add it to the report

## What we currently have

- Flask dashboard with live webcam input.
- YOLO object detection and tracking.
- Basic direction estimation: left, center, right.
- Approximate proximity estimation: near, medium, far.
- Basic movement estimation: approaching, moving away, stationary.
- IF-THEN expert system using `inference.py` and `rules.json`.
- Spoken alerts using built-in text-to-speech on macOS and Windows.
- Temporary nearby-person alert rule.

## How to run the project

- Clone the repository.
- Install dependencies from `requirements.txt`.
- Activate the Python virtual environment.
- Run `app.py` from inside the `code` folder.
- Open http://127.0.0.1:5000 in your browser.

## Testing with a video file

Instead of the webcam, you can run a recorded video through the same detection and rules:

```
python app.py --video videos/demo.mp4
```

- The video plays at normal speed and starts over when it ends. Add `--no-loop` to stop at the end instead.
- If detection can't keep up, frames are skipped so the video stays at real-time speed, the same as with a live webcam. Add `--every-frame` to process every frame instead (playback will slow down).
- Put test clips in `code/videos/`. That folder is ignored by git so large videos don't get committed.
- Use `--camera 1` (or another number) to pick a different webcam.

## Remaining Features in Scope

- **Car detection:** Implement and test reliable car detection and approaching-vehicle warnings.
- **Stop sign detection:** Implement and test reliable stop sign detection and spoken alerts.
- **Obstacle detection:** Identify obstacles that may be directly in the user's walking path.
- **Animal detection:** Detect animals and trigger an appropriate warning.
- **Expert system:** Expand the IF-THEN rules to handle different objects and situations.
- **Directional audio:** Provide simplified left, center, and right audio cues.
- **Haptic feedback:** Simulate vibration alerts on the dashboard for urgent warnings.
- **Improved context:** Improve estimates of object proximity, movement, and potential danger.
- **Testing:** Test the system with different objects, distances, movements, and environments.

---
Sayhan 1:40pm
