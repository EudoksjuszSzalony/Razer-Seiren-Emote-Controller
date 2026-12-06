"""Isolated SEC 2.0 QML preview. Does not initialize HID, tray or the updater."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from PySide6.QtCore import QObject, Property, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QFileDialog

import seiren_emote_bridge as bridge
from emote_importer import EMOTES_DIR
from media_library import import_user_media
from sec2.models import EmoteFilterModel, EmoteLibraryModel

ROOT = Path(__file__).resolve().parents[1]
QML = Path(__file__).resolve().parent / "ui" / "Main.qml"


class StudioState(QObject):
    statusChanged = Signal()

    def __init__(self, model: EmoteLibraryModel):
        super().__init__()
        self._model = model
        self._status = "Library ready"
        config = bridge.read_config()
        self._brightness = f"{round(config['brightness'] * 100)}%"
        self._speed = f"{config['speed']:.2f}×"
        direction, mirror = bridge.display_controls(config["transform"])
        self._orientation = direction + (" · Mirrored" if mirror else "")
        try:
            self._version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        except OSError:
            self._version = "development"

    @Property(str, constant=True)
    def version(self):
        return self._version

    @Property(str, constant=True)
    def brightnessText(self):
        return self._brightness

    @Property(str, constant=True)
    def speedText(self):
        return self._speed

    @Property(str, constant=True)
    def orientationText(self):
        return self._orientation

    @Property(str, notify=statusChanged)
    def status(self):
        return self._status

    @Slot()
    def refreshLibrary(self):
        self._model.refresh()
        self._status = f"Found {self._model.count} emotes"
        self.statusChanged.emit()

    @Slot()
    def openMediaFolder(self):
        EMOTES_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(EMOTES_DIR)))

    @Slot()
    def addEmotes(self):
        # UI-02 will move large import jobs off the GUI thread.
        files, _ = QFileDialog.getOpenFileNames(
            None, "Add PNG/GIF emotes", str(Path.home()),
            "Emotes (*.png *.gif);;All files (*)",
        )
        if not files:
            return
        added, skipped = import_user_media(files, EMOTES_DIR)
        self._model.refresh()
        self._status = f"Imported {added} emotes; skipped {skipped}"
        self.statusChanged.emit()


def main(argv=None):
    parser = argparse.ArgumentParser(description="SEC 2.0 Razer Next Studio preview")
    parser.add_argument("--smoke", action="store_true", help="Load QML and quit; no HID access")
    args = parser.parse_args(argv)
    if args.smoke and os.name != "nt":
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    # Selecting a Quick Controls style must precede application initialization.
    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Seiren Emote Controller — Studio Preview")
    # Parent bridges to QApplication so QML bindings outlive the QQmlEngine.
    model = EmoteLibraryModel(EMOTES_DIR, parent=app)
    filtered = EmoteFilterModel(model, parent=app)
    state = StudioState(model)
    state.setParent(app)
    engine = QQmlApplicationEngine()
    engine.warnings.connect(lambda warnings: [
        print("QML: " + warning.toString(), file=sys.stderr) for warning in warnings
    ])
    ctx = engine.rootContext()
    ctx.setContextProperty("libraryModel", model)
    ctx.setContextProperty("libraryFilter", filtered)
    ctx.setContextProperty("studioState", state)
    engine.load(QUrl.fromLocalFile(str(QML)))
    if not engine.rootObjects():
        print("SEC2 QML smoke FAIL: root window could not load", file=sys.stderr)
        return 2
    if args.smoke:
        title = engine.rootObjects()[0].property("title") or ""
        if state.version not in title:
            print("SEC2 QML smoke FAIL: application version binding", file=sys.stderr)
            return 3
        QTimer.singleShot(120, app.quit)
    result = app.exec()
    if args.smoke and result == 0:
        print("SEC2 QML smoke PASS")
    return result
