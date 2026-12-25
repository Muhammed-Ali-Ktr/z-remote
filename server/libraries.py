"""Open only the three built-in Windows media locations."""
import subprocess
import sys

LIBRARIES = {"photo": "shell:My Pictures", "audio": "shell:My Music", "video": "shell:My Video"}


def open_library(kind):
    if sys.platform != "win32" or not isinstance(kind, str) or kind not in LIBRARIES:
        return False
    subprocess.Popen(["explorer.exe", LIBRARIES[kind]])
    return True
