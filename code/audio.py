import platform
import subprocess

def speak(message):
    """Speak an alert out loud on macOS, Windows, or Linux.

    If no speech tool is available, print the alert instead so the
    app keeps running.
    """
    system = platform.system()

    try:
        if system == "Darwin":
            subprocess.Popen(["say", message])

        elif system == "Windows":
            safe_message = message.replace("'", "''")
            script = (
                "Add-Type -AssemblyName System.Speech; "
                "(New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                f".Speak('{safe_message}')"
            )
            subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", script],
                creationflags=subprocess.CREATE_NO_WINDOW
            )

        else:
            subprocess.Popen(["espeak", message])

    except (FileNotFoundError, OSError):
        print("ALERT:", message)
