"""The drawing session: photo on the left, controls on the right."""
from __future__ import annotations

from typing import List

from PySide6.QtCore import QPoint, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QWidget,
)

from ..imageloader import ImageLoader, image_key
from ..library import ZipEntry
from ..session import Selection, Session
from ..settings import DEFAULT_DURATION_MIN, DURATIONS_MIN
from ..sound import play_bell
from ..timer import PoseTimer, format_mmss
from .imageview import ImageView
from .style import STYLE

PANEL_WIDTH = 220
HOT_ZONE = 8  # px along the docked edge that reveals a hidden panel
DOCKS = ("left", "bottom")


class _HotZone(QWidget):
    entered = Signal()

    def enterEvent(self, e) -> None:
        self.entered.emit()


class SessionScreen(QWidget):
    quitRequested = Signal()
    finished = Signal(str)  # back to picker, with a message

    def __init__(self, entries: List[ZipEntry], minutes: int = DEFAULT_DURATION_MIN, parent=None):
        super().__init__(parent)
        self.setObjectName("screen")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)

        self.session = Session(entries)
        self.loader = ImageLoader(self)
        self.loader.loaded.connect(self._on_loaded)
        self.timer = PoseTimer()
        self._keep_view_on_load = False
        self._shown_key = None
        self.sel: Selection = None

        self.view = ImageView(self)
        self.view.clicked.connect(self.hide_panel)

        # --- controls -----------------------------------------------------
        self.timer_label = QLabel("")
        self.timer_label.setObjectName("timer")
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.duration_cb = QComboBox()
        for m in DURATIONS_MIN:
            self.duration_cb.addItem(f"{m} min", m)
        self.duration_cb.setCurrentIndex(DURATIONS_MIN.index(minutes))
        self.duration_cb.activated.connect(self._duration_chosen)

        self.extend_btn = self._button("Extend…", self._extend_menu)
        self.skip_btn = self._button("Skip pose", self.skip_pose)
        self.left_btn = self._button("◀  Rotate left", lambda: self.rotate(-1))
        self.right_btn = self._button("Rotate right  ▶", lambda: self.rotate(+1))
        self.dump_btn = self._button("Dump pose", self.dump_pose, "danger")
        self.zoom_out_btn = self._button("−", lambda: self.view.zoom_by(1 / 1.25))
        self.zoom_in_btn = self._button("+", lambda: self.view.zoom_by(1.25))
        self.fit_btn = self._button("Fit", self.view.reset_view)
        self.dock_btn = self._button("", self.toggle_dock)
        self.quit_btn = self._button("Quit", self.quitRequested.emit)

        self.info = QLabel("")
        self.info.setObjectName("info")
        self.info.setWordWrap(True)
        self.info.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.zoom_group = QWidget()
        zoom_row = QHBoxLayout(self.zoom_group)
        zoom_row.setContentsMargins(0, 0, 0, 0)
        zoom_row.setSpacing(6)
        for b in (self.zoom_out_btn, self.zoom_in_btn, self.fit_btn):
            zoom_row.addWidget(b)

        # The panel is a drawer floating over the photo (the photo always fills the window).
        self.panel = QWidget(self)
        self.panel.setObjectName("panelbar")
        self.panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.grid = QGridLayout(self.panel)
        self.grid.setSpacing(10)
        # Small timer shown in the lower-right corner while the panel is hidden.
        self.corner_timer = QLabel("", self)
        self.corner_timer.setObjectName("cornertimer")
        self.corner_timer.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.corner_timer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.corner_timer.hide()
        self.hot_zone = _HotZone(self)
        self.hot_zone.entered.connect(self.show_panel)
        self.hot_zone.hide()

        self.dock = QSettings().value("panel/dock", "left")
        if self.dock not in DOCKS:
            self.dock = "left"
        self._apply_dock()

        # --- keyboard -----------------------------------------------------
        for keys, fn in (
            ("Left", lambda: self.rotate(-1)), ("Right", lambda: self.rotate(+1)),
            ("S", self.skip_pose), ("D", self.dump_pose), ("H", self.toggle_panel),
            ("+", self.zoom_in_btn.click), ("=", self.zoom_in_btn.click),
            ("-", self.zoom_out_btn.click), ("0", self.fit_btn.click),
            ("Esc", lambda: self.finished.emit("")),
        ):
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            sc.activated.connect(fn)

        # --- clock --------------------------------------------------------
        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(200)
        self.tick_timer.timeout.connect(self._tick)

    def _button(self, text, slot, name="panel") -> QPushButton:
        b = QPushButton(text)
        b.setObjectName(name)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(lambda _=False: slot())
        return b

    # -- drawer panel ------------------------------------------------------
    def _apply_dock(self) -> None:
        """Re-arrange the controls for the current dock position."""
        g = self.grid
        while g.count():
            g.takeAt(0)
        for i in range(20):
            g.setRowStretch(i, 0)
            g.setColumnStretch(i, 0)
            g.setRowMinimumHeight(i, 0)
        if self.dock == "left":
            g.setContentsMargins(14, 18, 14, 18)
            rows = [self.timer_label, self.duration_cb, self.extend_btn, None,
                    self.skip_btn, self.left_btn, self.right_btn, self.dump_btn, None,
                    self.zoom_group, self.dock_btn, "stretch", self.info, self.quit_btn]
            for r, w in enumerate(rows):
                if w is None:
                    g.setRowMinimumHeight(r, 12)
                elif w == "stretch":
                    g.setRowStretch(r, 1)
                else:
                    g.addWidget(w, r, 0)
            self.dock_btn.setText("Move panel to bottom")
        else:
            g.setContentsMargins(16, 12, 16, 12)
            for c in range(6):
                g.setColumnStretch(c, 1)
            top = [self.timer_label, self.duration_cb, self.extend_btn,
                   self.info, self.dock_btn, self.quit_btn]
            for c, w in enumerate(top):
                g.addWidget(w, 0, c)
            for c, w in enumerate([self.skip_btn, self.left_btn, self.right_btn, self.dump_btn]):
                g.addWidget(w, 1, c)
            g.addWidget(self.zoom_group, 1, 4, 1, 2)
            self.dock_btn.setText("Move panel to left")
        self._layout_overlay()

    def _layout_overlay(self) -> None:
        w, h = self.width(), self.height()
        self.view.setGeometry(0, 0, w, h)
        if self.dock == "left":
            self.panel.setGeometry(0, 0, PANEL_WIDTH, h)
            self.hot_zone.setGeometry(0, 0, HOT_ZONE, h)
        else:
            ph = self.grid.totalMinimumSize().height()
            self.panel.setGeometry(0, h - ph, w, ph)
            self.hot_zone.setGeometry(0, h - HOT_ZONE, w, HOT_ZONE)
        self.panel.raise_()
        self.hot_zone.raise_()
        self._place_corner_timer()

    def _place_corner_timer(self) -> None:
        self.corner_timer.adjustSize()
        t = self.corner_timer
        t.move(self.width() - t.width() - 16, self.height() - t.height() - 16)
        t.raise_()

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._layout_overlay()

    def toggle_dock(self) -> None:
        self.dock = "bottom" if self.dock == "left" else "left"
        QSettings().setValue("panel/dock", self.dock)
        self._apply_dock()

    def hide_panel(self) -> None:
        self.panel.hide()
        self.hot_zone.show()
        self.hot_zone.raise_()
        self.corner_timer.show()
        self._place_corner_timer()

    def show_panel(self) -> None:
        self.hot_zone.hide()
        self.corner_timer.hide()
        self.panel.show()
        self.panel.raise_()

    def toggle_panel(self) -> None:
        self.show_panel() if self.panel.isHidden() else self.hide_panel()

    # -- lifecycle ---------------------------------------------------------
    def begin(self) -> None:
        sel = self.session.skip_pose()
        if sel is None:
            self.finished.emit("These zips contain no poses.")
            return
        self._show(sel, keep_view=False)
        self._restart_timer()
        self.tick_timer.start()

    def stop(self) -> None:
        self.tick_timer.stop()

    # -- actions -----------------------------------------------------------
    def skip_pose(self) -> None:
        self._new_pose(self.session.skip_pose())

    def dump_pose(self) -> None:
        self._new_pose(self.session.dump_pose())

    def rotate(self, step: int) -> None:
        sel = self.session.rotate(step)
        if sel:
            self._show(sel, keep_view=True)

    def _new_pose(self, sel) -> None:
        if sel is None:
            self.stop()
            self.finished.emit("Every pose has been dumped — session ended.")
            return
        self._show(sel, keep_view=False)
        self._restart_timer()

    # -- display -----------------------------------------------------------
    def _show(self, sel: Selection, keep_view: bool) -> None:
        self.sel = sel
        self._keep_view_on_load = keep_view
        self._shown_key = image_key(sel.entry, sel.member)
        self.info.setText(
            f"{sel.entry.title} · {sel.pose.name}\n"
            f"photo {sel.index + 1}/{sel.count}"
            + (f"\n{len(self.session.dumped)} dumped" if self.session.dumped else "")
        )
        self.loader.request(sel.entry, sel.member)
        for step in (+1, -1):  # warm the neighbours so rotating feels instant
            self.loader.request(sel.entry, sel.member_at(step), prefetch=True)

    def _on_loaded(self, key: str, img) -> None:
        if key == self._shown_key:
            self.view.set_image(img, keep_view=self._keep_view_on_load)

    # -- timer -------------------------------------------------------------
    def _minutes(self) -> int:
        return int(self.duration_cb.currentData())

    def _restart_timer(self) -> None:
        self.timer.start(self._minutes() * 60)
        self._update_clock()

    def _duration_chosen(self, _index: int) -> None:
        self._restart_timer()  # new duration restarts the countdown

    def _extend_menu(self) -> None:
        menu = QMenu(self)
        header = menu.addAction("Extend by…")
        header.setEnabled(False)
        for m in DURATIONS_MIN:
            menu.addAction(f"{m} min", lambda m=m: self._extend(m))
        menu.exec(self.extend_btn.mapToGlobal(QPoint(0, self.extend_btn.height())))

    def _extend(self, minutes: int) -> None:
        self.timer.extend(minutes * 60)
        self._update_clock()

    def _update_clock(self) -> None:
        text = format_mmss(self.timer.remaining())
        self.timer_label.setText(text)
        if self.corner_timer.text() != text:
            self.corner_timer.setText(text)
            if self.corner_timer.isVisible():
                self._place_corner_timer()

    def _tick(self) -> None:
        if self.timer.poll_bell():
            play_bell()
        if self.timer.expired:
            self.skip_pose()  # time's up: next pose, fresh countdown
        else:
            self._update_clock()
