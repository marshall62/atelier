"""Full-window photo viewer: fit-to-window by default, zoom (wheel/buttons) and drag-pan."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QWidget

ZOOM_MIN, ZOOM_MAX = 0.25, 12.0  # relative to "fit"
SCALED_CACHE_MAX_PIXELS = 20e6


class ImageView(QWidget):
    clicked = Signal()  # a press-release without dragging

    def __init__(self, parent=None):
        super().__init__(parent)
        self._img = QImage()
        self._zoom = 1.0
        self._pan = QPointF(0, 0)
        self._cache = None  # (key, scaled QImage)
        self._drag = None
        self._moved = False
        self._message = "Loading…"
        self.setMinimumSize(200, 200)

    # -- public ----------------------------------------------------------
    def set_image(self, img: QImage, keep_view: bool = False) -> None:
        self._img = img
        self._cache = None
        self._message = "" if not img.isNull() else "Could not load image"
        if not keep_view:
            self._zoom, self._pan = 1.0, QPointF(0, 0)
        self._clamp()
        self.update()

    def zoom_by(self, factor: float, anchor: QPointF = None) -> None:
        if self._img.isNull():
            return
        new = max(ZOOM_MIN, min(ZOOM_MAX, self._zoom * factor))
        f = new / self._zoom
        a = anchor if anchor is not None else self._center()
        q = a - self._center() - self._pan
        self._pan = (a - self._center()) - q * f
        self._zoom = new
        self._clamp()
        self.update()

    def reset_view(self) -> None:
        self._zoom, self._pan = 1.0, QPointF(0, 0)
        self.update()

    # -- geometry --------------------------------------------------------
    def _center(self) -> QPointF:
        return QPointF(self.width() / 2, self.height() / 2)

    def _scale(self) -> float:
        iw, ih = self._img.width(), self._img.height()
        fit = min(self.width() / iw, self.height() / ih)
        return fit * self._zoom

    def _clamp(self) -> None:
        if self._img.isNull():
            return
        s = self._scale()
        mx = max(0.0, (self._img.width() * s - self.width()) / 2)
        my = max(0.0, (self._img.height() * s - self.height()) / 2)
        self._pan = QPointF(max(-mx, min(mx, self._pan.x())), max(-my, min(my, self._pan.y())))

    # -- events ----------------------------------------------------------
    def resizeEvent(self, e) -> None:
        self._clamp()
        super().resizeEvent(e)

    def wheelEvent(self, e) -> None:
        self.zoom_by(1.0015 ** e.angleDelta().y(), e.position())

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = (e.position(), QPointF(self._pan))
            self._moved = False
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, e) -> None:
        if self._drag:
            start, pan0 = self._drag
            if (e.position() - start).manhattanLength() > 5:
                self._moved = True
            self._pan = pan0 + (e.position() - start)
            self._clamp()
            self.update()

    def mouseReleaseEvent(self, e) -> None:
        was_click = self._drag is not None and not self._moved
        self._drag = None
        self.unsetCursor()
        if was_click and e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#111113"))
        if self._img.isNull():
            p.setPen(QColor("#6a6a70"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._message)
            return
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        s = self._scale()
        dw, dh = self._img.width() * s, self._img.height() * s
        c = self._center() + self._pan
        target = QRectF(c.x() - dw / 2, c.y() - dh / 2, dw, dh)
        dpr = self.devicePixelRatioF()
        if s < 1 and dw * dh * dpr * dpr <= SCALED_CACHE_MAX_PIXELS:
            # downscaling: pre-scale once with a good filter, pan/redraw is then cheap
            size = QSize(round(dw * dpr), round(dh * dpr))
            key = (self._img.cacheKey(), size.width(), size.height())
            if not self._cache or self._cache[0] != key:
                scaled = self._img.scaled(size, Qt.AspectRatioMode.IgnoreAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)
                scaled.setDevicePixelRatio(dpr)
                self._cache = (key, scaled)
            p.drawImage(target.topLeft(), self._cache[1])
        else:
            vis = target.intersected(QRectF(self.rect()))
            src = QRectF((vis.x() - target.x()) / s, (vis.y() - target.y()) / s,
                         vis.width() / s, vis.height() / s)
            p.drawImage(vis, self._img, src)
