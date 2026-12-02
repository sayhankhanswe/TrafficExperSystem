# Traffic Expert System

## What we currently have

- Flask dashboard with live webcam input.
- YOLO object detection and tracking.
- Basic direction estimation: left, center, right.
- Approximate proximity estimation: near, medium, far.
- Basic movement estimation: approaching, moving away, stationary.
- IF-THEN expert system using `inference.py` and `rules.json`.
- Spoken alerts using macOS text-to-speech.
- Temporary nearby-person alert rule.

## How to run the project

- Clone the repository.
- Install dependencies from `requirements.txt`.
- Activate the Python virtual environment.
- Run `app.py` from inside the `code` folder.
- Open http://127.0.0.1:5000 in your browser.
