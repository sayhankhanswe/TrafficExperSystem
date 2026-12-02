import subprocess

def speak(message):
    subprocess.Popen(["say", message])
