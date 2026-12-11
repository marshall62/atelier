"""First screen: pick zip files (cards) and the image selection mode."""
from __future__ import annotations

from pathlib import Path
from typing import List

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QSize, Qt, Signal
from PySide6.QtGui import QIcon, QImage, QImageReader, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ..library import ZipEntry, scan_directory
from .style import STYLE
from ..settings import DEFAULT_DURATION_MIN, DURATIONS_MIN

THUMB = QSize(260, 260)
MODE_RANDOM = "random"
MODE_MANUAL = "manual"

def _thumbnail_icon(entry: ZipEntry) -> QIcon:
    member = entry.thumbnail_member
    pm = QPixmap(THUMB)
    pm.fill(Qt.GlobalColor.darkGray)
    if member:
        try:
            data = QByteArray(entry.read(member))
            buf = QBuffer(data)
            buf.open(QIODevice.OpenModeFlag.ReadOnly)
            reader = QImageReader(buf)
            reader.setAutoTransform(True)
            size = reader.size()
            if size.isValid():  # decode at reduced size: fast for big JPEGs
                reader.setScaledSize(size.scaled(THUMB * 2, Qt.AspectRatioMode.KeepAspectRatio))
            img = reader.read()
            if not img.isNull():
                pm = QPixmap.fromImage(img)
        except Exception:
            pass
    return QIcon(pm.scaled(THUMB, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation))


class PickerScreen(QWidget):
    # (selected zip paths, mode, pose duration in minutes)
    startRequested = Signal(list, str, int)
    quitRequested = Signal()

    def __init__(self, zip_dir: Path, parent=None):
        super().__init__(parent)
        self.zip_dir = zip_dir
        self.entries: List[ZipEntry] = []
        self.setObjectName("screen")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)

        title = QLabel("Choose models")
        title.setObjectName("title")
        hint = QLabel("Click cards to select one or more.")
        hint.setObjectName("hint")
        self.path_label = QLabel(str(zip_dir))
        self.path_label.setObjectName("path")

        self.list = QListWidget()
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setIconSize(THUMB)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.list.setWordWrap(True)
        self.list.setUniformItemSizes(True)
        self.list.setGridSize(QSize(THUMB.width() + 44, THUMB.height() + 100))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.itemSelectionChanged.connect(self._update_state)

        self.empty_label = QLabel()
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setObjectName("hint")

        self.random_rb = QRadioButton("Random images")
        self.manual_rb = QRadioButton("I choose the images")
        self.random_rb.setChecked(True)
        self.manual_rb.setEnabled(False)  # not built yet
        self.manual_rb.setToolTip("Coming later")
        group = QButtonGroup(self)
        group.addButton(self.random_rb)
        group.addButton(self.manual_rb)

        self.duration_cb = QComboBox()
        for m in DURATIONS_MIN:
            self.duration_cb.addItem(f"{m} min", m)
        self.duration_cb.setCurrentIndex(DURATIONS_MIN.index(DEFAULT_DURATION_MIN))

        self.summary = QLabel("")
        self.summary.setObjectName("hint")
        self.start_btn = QPushButton("Start session")
        self.start_btn.setObjectName("start")
        self.start_btn.clicked.connect(self._start)
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.reload)
        quit_btn = QPushButton("Quit")
        quit_btn.clicked.connect(self.quitRequested)

        bar = QHBoxLayout()
        bar.addWidget(self.random_rb)
        bar.addWidget(self.manual_rb)
        bar.addSpacing(24)
        bar.addWidget(QLabel("Pose duration"))
        bar.addWidget(self.duration_cb)
        bar.addStretch(1)
        bar.addWidget(refresh_btn)
        bar.addWidget(quit_btn)
        bar.addWidget(self.start_btn)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 24)
        root.setSpacing(10)
        root.addWidget(title)
        root.addWidget(hint)
        root.addWidget(self.path_label)
        root.addWidget(self.list, 1)
        root.addWidget(self.empty_label, 1)
        root.addWidget(self.summary)
        root.addLayout(bar)

        self.reload()

    # -- data -------------------------------------------------------------
    def reload(self) -> None:
        self.list.clear()
        self.entries = scan_directory(self.zip_dir) if self.zip_dir.is_dir() else []
        for e in self.entries:
            item = QListWidgetItem(
                _thumbnail_icon(e),
                f"{e.title}\n{e.pose_count} poses · {e.image_count} photos",
            )
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
            item.setData(Qt.ItemDataRole.UserRole, str(e.path))
            item.setToolTip(str(e.path))
            self.list.addItem(item)
        has = bool(self.entries)
        self.list.setVisible(has)
        self.empty_label.setVisible(not has)
        if not has:
            self.empty_label.setText(f"No .zip files found in\n{self.zip_dir}")
        self._update_state()

    # -- state ------------------------------------------------------------
    def selected_paths(self) -> List[Path]:
        return [Path(i.data(Qt.ItemDataRole.UserRole)) for i in self.list.selectedItems()]

    def selected_entries(self) -> List[ZipEntry]:
        sel = {str(p) for p in self.selected_paths()}
        return [e for e in self.entries if str(e.path) in sel]

    def notice(self, text: str) -> None:
        self.summary.setText(text)

    def mode(self) -> str:
        return MODE_RANDOM if self.random_rb.isChecked() else MODE_MANUAL

    def _update_state(self) -> None:
        sel = {str(p) for p in self.selected_paths()}
        chosen = [e for e in self.entries if str(e.path) in sel]
        self.start_btn.setEnabled(bool(chosen))
        if chosen:
            poses = sum(e.pose_count for e in chosen)
            photos = sum(e.image_count for e in chosen)
            self.summary.setText(f"{len(chosen)} selected · {poses} poses · {photos} photos")
        else:
            self.summary.setText("Nothing selected")

    def duration_minutes(self) -> int:
        return int(self.duration_cb.currentData())

    def _start(self) -> None:
        paths = self.selected_paths()
        if paths:
            self.startRequested.emit(paths, self.mode(), self.duration_minutes())
