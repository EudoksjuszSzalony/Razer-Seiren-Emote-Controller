"""Isolated SEC 2.0 QML preview. Does not initialize HID, tray or the updater."""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys

from PySide6.QtCore import QObject, Property, QMetaObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QFileDialog

import seiren_emote_bridge as bridge
from emote_importer import EMOTES_DIR
from media_library import import_user_media
from sec2.build_version import preview_version
from sec2.models import EmoteFilterModel, EmoteLibraryModel
from sec2.thumbnail_provider import EmoteThumbnailProvider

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
            self._preview_version = preview_version(ROOT)
        except (OSError, ValueError):
            self._version = "development"
            self._preview_version = "development"

    @Property(str, constant=True)
    def version(self):
        return self._version

    @Property(str, constant=True)
    def previewVersion(self):
        return self._preview_version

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
    app.aboutToQuit.connect(model.shutdown)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("secemotes", EmoteThumbnailProvider(EMOTES_DIR))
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
        root = engine.rootObjects()[0]
        if state.previewVersion not in (root.property("title") or ""):
            print("SEC2 QML smoke FAIL: preview version binding", file=sys.stderr)
            return 3

        def verify_layout():
            """Exercise responsive QML layout at three densities and breakpoints."""
            grid = root.findChild(QObject, "emoteGrid")
            library = root.findChild(QObject, "libraryPage")
            if grid is None or library is None:
                print("SEC2 QML smoke FAIL: missing library/grid", file=sys.stderr)
                app.exit(4)
                return
            try:
                seen_columns = set()
                for density in range(3):
                    library.setProperty("density", density)
                    for width in (720, 960, 1000, 1249, 1250, 1408, 1920):
                        root.setProperty("width", width)
                        app.processEvents()
                        view_width = float(grid.property("width"))
                        cols = int(grid.property("columnCount"))
                        cell_width = float(grid.property("cellWidth"))
                        target = int(grid.property("preferredCellWidth"))
                        assert view_width > 100, (width, view_width)
                        assert cols == max(1, math.floor(view_width / target))
                        assert abs(cols * cell_width - view_width) < 0.1
                        assert cell_width >= target or cols == 1
                        seen_columns.add(cols)
                assert len(seen_columns) >= 3, seen_columns

                # Manual collapse must reclaim the right panel's width;
                # the lower bar must provide a working Preview affordance.
                panel = root.findChild(QObject, "desktopDevicePanel")
                bar = root.findChild(QObject, "bottomDeviceBar")
                drawer = root.findChild(QObject, "devicePreviewDrawer")
                assert panel is not None and bar is not None and drawer is not None

                root.setProperty("width", 1408)
                root.setProperty("devicePanelOpen", True)
                app.processEvents()
                assert bool(panel.property("visible"))
                assert not bool(bar.property("visible"))

                root.setProperty("devicePanelOpen", False)
                app.processEvents()
                assert not bool(panel.property("visible"))
                assert bool(bar.property("visible"))
                assert QMetaObject.invokeMethod(root, "showDevicePreview")
                app.processEvents()
                assert bool(panel.property("visible"))
                assert not bool(bar.property("visible"))

                root.setProperty("width", 880)
                app.processEvents()
                assert not bool(panel.property("visible"))
                assert bool(bar.property("visible"))
                assert QMetaObject.invokeMethod(root, "showDevicePreview")
                app.processEvents()
                assert bool(drawer.property("visible"))
                assert QMetaObject.invokeMethod(root, "collapseDevicePreview")

                preview_button = root.findChild(QObject, "previewDeviceButton")
                assert preview_button is not None
                # A 44 DIP hit target and enough width for icon + two labels.
                assert float(preview_button.property("width")) >= 150
                assert float(preview_button.property("height")) >= 40

                # Opening actual popups exercises the custom Basic-style
                # menu delegates, not just their presence in the QML tree.
                for name in ("libraryActionsMenu", "sortStudioMenu",
                             "densityStudioMenu"):
                    menu = root.findChild(QObject, name)
                    assert menu is not None, name
                    assert QMetaObject.invokeMethod(menu, "open"), name
                    app.processEvents()
                    assert bool(menu.property("visible")), name
                    # Checkable MenuItems must suppress the Basic default
                    # indicator; only StudioMenuItem's own tick may appear.
                    if name != "libraryActionsMenu":
                        indicators = menu.findChildren(
                            QObject, "suppressedNativeMenuIndicator"
                        )
                        assert indicators, (name, "no custom indicator")
                        assert all(not bool(i.property("visible")) for i in indicators)
                        ticks = menu.findChildren(QObject, "menuSelectedCheckmark")
                        assert len(ticks) == 3, (name, len(ticks))
                        assert sum(bool(t.property("visible")) for t in ticks) == 1, name
                    assert QMetaObject.invokeMethod(menu, "close"), name
                    app.processEvents()
            except (AssertionError, TypeError, ValueError, RuntimeError) as error:
                print(f"SEC2 QML smoke FAIL: responsive grid {error}", file=sys.stderr)
                app.exit(5)
                return
            app.quit()

        QTimer.singleShot(180, verify_layout)
    result = app.exec()
    if args.smoke and result == 0:
        print("SEC2 QML smoke PASS")
    return result
