"""8x8 pixel-perfect, bounded and asynchronous Qt Quick thumbnail provider.

Matches SEC 1.x: use the second frame when a GIF has multiple frames,
composite transparency over black and resize with Pillow NEAREST. The result
is an actual 8x8 QImage, never a pre-blurred, 64x64 thumbnail.
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from threading import Lock
from urllib.parse import unquote

from PIL import Image
from PySide6.QtCore import QSize
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider


def thumbnail_image(path: Path) -> QImage:
    """Decode one image frame without interpolating RGB pixels."""
    with Image.open(path) as image:
        count = getattr(image, "n_frames", 1)
        image.seek(1 if count > 1 else 0)
        rgba = image.convert("RGBA").resize((8, 8), Image.Resampling.NEAREST)
        matte = Image.new("RGBA", (8, 8), (0, 0, 0, 255))
        matte.alpha_composite(rgba)
        # Copy detaches QImage memory from local Python/Pillow buffers.
        return QImage(matte.tobytes(), 8, 8, 32, QImage.Format_RGBA8888).copy()


class EmoteThumbnailProvider(QQuickImageProvider):
    """Qt caches by versioned URL; LRU also bounds retained Python QImages."""

    def __init__(self, folder: Path, capacity: int = 256):
        super().__init__(QQuickImageProvider.Image,
                         QQuickImageProvider.ForceAsynchronousImageLoading)
        self.folder = Path(folder)
        self.capacity = max(1, capacity)
        self._cache: OrderedDict[str, QImage] = OrderedDict()
        self._lock = Lock()

    def requestImage(self, identifier: str, size: QSize, requestedSize: QSize):
        filename = unquote(identifier.split("?", 1)[0])
        # Prevent source=... from reaching files outside the emote library.
        if not filename or filename in (".", "..") or "/" in filename or "\\" in filename:
            return QImage()
        path = self.folder / filename
        if path.is_symlink() or path.suffix.lower() not in (".png", ".gif", ".webp", ".bmp", ".jpg", ".jpeg"):
            return QImage()

        with self._lock:
            cached = self._cache.get(identifier)
            if cached is not None:
                self._cache.move_to_end(identifier)
                size.setWidth(cached.width())
                size.setHeight(cached.height())
                return cached
        try:
            thumbnail = thumbnail_image(path)
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError):
            return QImage()
        with self._lock:
            self._cache[identifier] = thumbnail
            self._cache.move_to_end(identifier)
            while len(self._cache) > self.capacity:
                self._cache.popitem(last=False)
        size.setWidth(thumbnail.width())
        size.setHeight(thumbnail.height())
        # Qt Quick scales this tiny source on GPU using smooth:false (nearest).
        return thumbnail
