"""Background image decoding with a small cache, so large JPEGs never block the UI."""
from __future__ import annotations

from collections import OrderedDict

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QRunnable, QThreadPool, Signal
from PySide6.QtGui import QImage, QImageReader

from .library import ZipEntry

CACHE_SIZE = 5  # full-resolution images are large; keep few


def image_key(entry: ZipEntry, member: str) -> str:
    return f"{entry.path}|{member}"


class _Signals(QObject):
    done = Signal(str, QImage)


class _Job(QRunnable):
    def __init__(self, key: str, entry: ZipEntry, member: str, signals: _Signals):
        super().__init__()
        self.key, self.entry, self.member, self.signals = key, entry, member, signals

    def run(self) -> None:
        img = QImage()
        try:
            data = QByteArray(self.entry.read(self.member))  # must outlive the buffer
            buf = QBuffer(data)
            buf.open(QIODevice.OpenModeFlag.ReadOnly)
            reader = QImageReader(buf)
            reader.setAutoTransform(True)  # honour EXIF orientation
            img = reader.read()
        except Exception:
            pass
        self.signals.done.emit(self.key, img)


class ImageLoader(QObject):
    loaded = Signal(str, QImage)  # key, image (null image on failure)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(2)
        self._cache: "OrderedDict[str, QImage]" = OrderedDict()
        self._pending = set()
        self._signals = _Signals()
        self._signals.done.connect(self._on_done)

    def request(self, entry: ZipEntry, member: str, prefetch: bool = False) -> None:
        key = image_key(entry, member)
        if key in self._cache:
            self._cache.move_to_end(key)
            if not prefetch:
                self.loaded.emit(key, self._cache[key])
            return
        if key in self._pending:
            return
        self._pending.add(key)
        self._pool.start(_Job(key, entry, member, self._signals))

    def _on_done(self, key: str, img: QImage) -> None:
        self._pending.discard(key)
        if not img.isNull():
            self._cache[key] = img
            while len(self._cache) > CACHE_SIZE:
                self._cache.popitem(last=False)
        self.loaded.emit(key, img)
