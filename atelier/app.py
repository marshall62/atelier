from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget

from .ui.picker import PickerScreen
from .ui.session_screen import SessionScreen

DEFAULT_ZIP_DIR = Path(__file__).resolve().parent.parent / "zips"


class MainWindow(QMainWindow):
    def __init__(self, zip_dir: Path):
        super().__init__()
        self.setWindowTitle("Atelier")
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.picker = PickerScreen(zip_dir)
        self.picker.quitRequested.connect(self.close)
        self.picker.startRequested.connect(self.on_start)
        self.stack.addWidget(self.picker)
        self.session_screen = None
        QShortcut(QKeySequence("Ctrl+Q"), self, activated=self.close)
        QShortcut(QKeySequence("Esc"), self.picker, activated=self.close).setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut)

    def on_start(self, paths, mode, minutes) -> None:
        entries = self.picker.selected_entries()
        screen = SessionScreen(entries, minutes)
        screen.quitRequested.connect(self.close)
        screen.finished.connect(self.end_session)
        self.session_screen = screen
        self.stack.addWidget(screen)
        self.stack.setCurrentWidget(screen)
        screen.setFocus()
        screen.begin()

    def end_session(self, message: str = "") -> None:
        screen, self.session_screen = self.session_screen, None
        if screen is None:
            return
        screen.stop()
        self.stack.setCurrentWidget(self.picker)
        self.stack.removeWidget(screen)
        screen.deleteLater()
        if message:
            self.picker.notice(message)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="atelier")
    ap.add_argument("--zips", type=Path, default=DEFAULT_ZIP_DIR,
                    help="directory containing model .zip files")
    ap.add_argument("--windowed", action="store_true", help="don't go full screen")
    args = ap.parse_args(argv)

    app = QApplication(sys.argv[:1])
    app.setOrganizationName("atelier")
    app.setApplicationName("atelier")
    win = MainWindow(args.zips.expanduser())
    if args.windowed:
        win.resize(1000, 1300)
        win.show()
    else:
        win.showFullScreen()
    return app.exec()
