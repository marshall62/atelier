"""One-shot bell. Uses macOS afplay (non-blocking); falls back to the system beep."""
import subprocess
from pathlib import Path

_BELL = Path("/System/Library/Sounds/Glass.aiff")


def play_bell() -> None:
    try:
        if _BELL.exists():
            subprocess.Popen(["afplay", str(_BELL)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
    except OSError:
        pass
    from PySide6.QtWidgets import QApplication
    QApplication.beep()
