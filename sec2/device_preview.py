"""Selection preview for SEC 2.0's 8x8 device panel.

This module deliberately does not touch HID. It uses the established render
transform/brightness code so UI-03 can visualize a selected emote without
claiming it is playing on the microphone.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QThread, Signal

import seiren_emote_bridge as bridge


@dataclass(frozen=True)
class PreviewFrame:
    file_name: str
    frame_count: int
    colors: tuple[str, ...]


def _selected_frame(path: Path) -> tuple[Image.Image, int]:
    """Match library thumbnails: second frame for animations, first for static."""
    with Image.open(path) as image:
        count = max(1, int(getattr(image, "n_frames", 1)))
        image.seek(1 if count > 1 else 0)
        return image.convert("RGBA"), count


def frame_colors(frame, brightness, transform):
    oriented = bridge.transform_frame(frame, transform)
    baseline = bridge.display_transform("Down", True)
    oriented = bridge.transform_frame(oriented, bridge.inverse_transform(baseline))
    values = bridge.rgb_image_to_values(oriented, brightness ** (1 / 2.2), "normal", False)
    return tuple(f"#{r:02X}{g:02X}{b:02X}" for r, g, b in values)


def render_preview(path: Path, *, brightness: float, transform: str) -> PreviewFrame:
    """Return 64 physical-grid colors after current brightness/orientation.

    Snake mapping is intentionally disabled here: it is transport/wiring order.
    The visual grid represents physical LED coordinates, not flattened HID order.
    """
    frame, count = _selected_frame(Path(path))
    colors = frame_colors(frame, brightness, transform)
    if len(colors) != 64:
        raise ValueError(f"Expected 64 preview pixels, got {len(colors)}")
    return PreviewFrame(Path(path).name, count, colors)


class PreviewDecodeWorker(QThread):
    """Decode one selected frame without blocking the QML/GUI thread."""

    ready = Signal(int, object)
    failed = Signal(int, str)

    def __init__(self, generation: int, path: Path, brightness: float, transform: str):
        super().__init__()
        self.generation = generation
        self.path = Path(path)
        self.brightness = brightness
        self.transform = transform

    def run(self):
        if self.isInterruptionRequested():
            return
        try:
            frame = render_preview(
                self.path,
                brightness=self.brightness,
                transform=self.transform,
            )
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError) as error:
            if not self.isInterruptionRequested():
                self.failed.emit(self.generation, str(error))
            return
        if not self.isInterruptionRequested():
            self.ready.emit(self.generation, frame)
