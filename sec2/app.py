"""SEC 2.0 QML preview with device playback; tray and updater remain legacy."""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys
import logging
import json
import time
from tempfile import TemporaryDirectory

from PySide6.QtCore import QObject, Property, QMetaObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QFileDialog

import seiren_emote_bridge as bridge
from emote_importer import APP_DIR, EMOTES_DIR
from sec_crash import CrashJournal
from sec_telemetry import SessionTelemetry
from sec2.services import StudioServices
from windows_integration import configure_windows_app_identity
from media_library import import_user_media
from sec2.build_version import preview_version, is_stable_build
from sec2.device_preview import PreviewDecodeWorker
from sec2.playback import PlaybackWorker
from sec2.models import EmoteFilterModel, EmoteLibraryModel
from sec2.thumbnail_provider import EmoteThumbnailProvider

ROOT = Path(__file__).resolve().parents[1]
QML = Path(__file__).resolve().parent / "ui" / "Main.qml"


class StudioState(QObject):
    statusChanged = Signal()
    previewChanged = Signal()

    def __init__(self, model: EmoteLibraryModel, smoke=False):
        super().__init__()
        self._model = model
        self.telemetry = SessionTelemetry()
        self.crash_journal = None if smoke else CrashJournal(APP_DIR / "Diagnostics", self.telemetry)
        self._closed = False
        self._last_counts = (0, 0, 0)
        self._uncaught = None
        self._status = "Library ready"
        config = bridge.read_config()
        self._config = config
        self._smoke = smoke
        self._playback = None
        self._path = None
        self._selected_path = None
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(250)
        self._save_timer.timeout.connect(self._flush_settings)
        self._generation = 0
        self._device_status = "Preview only"
        self._playing = False
        self._now_playing = ""
        self._brightness_value = float(config["brightness"])
        self._speed_value = float(config["speed"])
        self._transform = config["transform"]
        self._brightness = f"{round(self._brightness_value * 100)}%"
        self._speed = f"{self._speed_value:.2f}×"
        direction, mirror = bridge.display_controls(self._transform)
        self._orientation = direction + (" · Mirrored" if mirror else "")
        self._preview_name = ""
        self._preview_file = ""
        self._preview_frames = 0
        self._preview_colors = ["#000000"] * 64
        self._tray_colors = []
        self._preview_status = "Select an emote to preview"
        self._preview_ready = False
        self._preview_generation = 0
        self._preview_workers: set[PreviewDecodeWorker] = set()
        try:
            self._version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
            self._preview_version = preview_version(ROOT)
        except (OSError, ValueError):
            self._version = "development"
            self._preview_version = "development"

        if not smoke and self.crash_journal.available:
            self._playback = PlaybackWorker(config)
            self._playback.start()
            self._poll = QTimer(self)
            self._poll.timeout.connect(self._pollPlayback)
            self._poll.start(50)
            last = config.get("last_emote")
            if last:
                QTimer.singleShot(0, lambda: self.selectPreview(Path(last).name))

    @Property(str, notify=statusChanged)
    def deviceStatus(self):
        return self._device_status

    @Property(bool, notify=statusChanged)
    def playing(self):
        return self._playing

    @Property(str, notify=statusChanged)
    def nowPlaying(self):
        return self._now_playing

    @Slot()
    def _pollPlayback(self):
        generation, status, playing, name, colors, count, tray_colors = self._playback.poll()
        counts = self._playback.transfer_counts()
        for key, old, new in zip(("frames_rendered", "transfers_ok", "transfer_failures"), self._last_counts, counts):
            self.telemetry.count(key, max(0, new - old))
        if counts[2] > self._last_counts[2]:
            self.telemetry.record("frame_transfer_failed")
        self._last_counts = counts
        if generation != self._generation and status != "Playback process stopped":
            return
        if playing:
            name = self._preview_name
        if (status, playing, name) != (self._device_status, self._playing, self._now_playing):
            if status != self._device_status:
                self.telemetry.record("connect_ok" if status == "Connected" else "connect_failed")
            if playing != self._playing:
                self.telemetry.record("playback_started" if playing else "playback_stopped")
                self.telemetry.count("playback_starts" if playing else "playback_stops")
            self._device_status, self._playing, self._now_playing = status, playing, name
            self.statusChanged.emit()
        if playing and (colors != self._preview_colors or tray_colors != self._tray_colors or self._preview_status != "Live playback"):
            self._preview_colors = colors
            self._tray_colors = tray_colors
            self._preview_frames = count
            self._preview_ready = True
            self._preview_status = "Live playback"
            self.previewChanged.emit()

    def _submit(self):
        if self._playback:
            self._playback.submit(self._path, self._generation, self._config)

    def _save(self):
        if not self._smoke:
            self._save_timer.start()
        self.statusChanged.emit()

    def _flush_settings(self):
        try:
            bridge.save_config(self._config)
            if self._status == "Could not save settings":
                self._status = "Settings saved"
        except OSError:
            logging.exception("Could not save settings to %s", bridge.CONFIG)
            self._status = "Could not save settings"
        self.statusChanged.emit()

    @Slot(str, result=bool)
    def setting(self, key):
        return bool(self._config.get(key, False))

    @Property(bool, notify=statusChanged)
    def clearOnExit(self):
        return self.setting("clear_on_exit")

    @Property(bool, notify=statusChanged)
    def animatedTray(self):
        return self.setting("animated_tray")

    @Property(bool, notify=statusChanged)
    def automaticUpdates(self):
        return self.setting("update_check")

    @Slot(str, bool)
    def setSetting(self, key, enabled):
        if key not in ("clear_on_exit", "animated_tray", "update_check"):
            return
        self._config[key] = bool(enabled)
        self._submit()
        self._save()

    @Property(bool, notify=statusChanged)
    def playbackRequested(self):
        return self._path is not None

    @Property(bool, notify=previewChanged)
    def hasSelection(self):
        return self._selected_path is not None

    @Slot()
    def togglePlayback(self):
        if self._path is not None:
            self.stopPlayback()
        elif self._selected_path is not None:
            self.selectPreview(self._selected_path.name)


    @Slot(float)
    def setBrightness(self, value):
        self._brightness_value = self._config["brightness"] = min(1., max(.1, value))
        self._brightness = f"{round(self._brightness_value * 100)}%"
        self._submit()
        self._save()

    @Slot(float)
    def setSpeed(self, value):
        self._speed_value = self._config["speed"] = min(3., max(.25, value))
        self._speed = f"{self._speed_value:.2f}×"
        self._submit()
        self._save()

    @Slot(str, bool)
    def setOrientation(self, direction, mirror):
        self._transform = self._config["transform"] = bridge.display_transform(direction, mirror)
        self._orientation = direction + (" · Mirrored" if mirror else "")
        self._submit()
        self._save()

    @Slot()
    def stopPlayback(self):
        self._path = None
        self._generation += 1
        self._preview_generation += 1
        self._config["last_emote"] = ""
        self._preview_colors = ["#000000"] * 64
        self._tray_colors = []
        self._preview_frames = 0
        self._preview_status = "Stopped"
        self._playing = False
        self._now_playing = ""
        self._preview_ready = False
        self._submit()
        self._save()
        self.previewChanged.emit()

    @Property(str, constant=True)
    def version(self):
        return self._version

    @Property(bool, constant=True)
    def stableBuild(self):
        try:
            return is_stable_build(ROOT)
        except (OSError, ValueError):
            return False

    @Property(str, constant=True)
    def previewVersion(self):
        return self._preview_version

    @Property(str, notify=statusChanged)
    def brightnessText(self):
        return self._brightness

    @Property(float, notify=statusChanged)
    def brightnessValue(self):
        return self._brightness_value

    @Property(str, notify=statusChanged)
    def speedText(self):
        return self._speed

    @Property(float, notify=statusChanged)
    def speedValue(self):
        return self._speed_value

    @Property(str, notify=statusChanged)
    def orientationText(self):
        return self._orientation

    @Property(str, notify=previewChanged)
    def previewName(self):
        return self._preview_name

    @Property(str, notify=previewChanged)
    def previewFile(self):
        return self._preview_file

    @Property(int, notify=previewChanged)
    def previewFrameCount(self):
        return self._preview_frames

    @Property("QVariantList", notify=previewChanged)
    def previewColors(self):
        return self._preview_colors

    @Property("QVariantList", notify=previewChanged)
    def trayColors(self):
        return self._tray_colors

    @Property(str, notify=previewChanged)
    def previewStatus(self):
        return self._preview_status

    @Property(bool, notify=previewChanged)
    def previewReady(self):
        return self._preview_ready

    @Property(str, notify=statusChanged)
    def status(self):
        return self._status

    @Slot(str)
    def selectPreview(self, filename):
        entry = self._model.entry_by_filename(filename)
        if entry is None:
            self._preview_status = "Preview source is no longer available"
            self._preview_ready = False
            self.previewChanged.emit()
            return

        self._path = entry.path
        self._selected_path = entry.path
        self._generation += 1
        self._config["last_emote"] = entry.path.name
        self._submit()
        self._save()
        self._preview_generation += 1
        generation = self._preview_generation
        for worker in tuple(self._preview_workers):
            worker.requestInterruption()

        self._preview_name = entry.name
        self._preview_file = entry.path.name
        self._preview_frames = 0
        self._preview_colors = ["#000000"] * 64
        self._tray_colors = []
        self._preview_status = "Rendering selected emote…"
        self._preview_ready = False
        self.previewChanged.emit()

        worker = PreviewDecodeWorker(
            generation,
            entry.path,
            self._brightness_value,
            self._transform,
        )
        self._preview_workers.add(worker)
        worker.ready.connect(self._applyPreviewFrame)
        worker.failed.connect(self._previewFailed)
        worker.finished.connect(self._previewWorkerFinished)
        worker.start()

    @Slot(int, object)
    def _applyPreviewFrame(self, generation, frame):
        if generation != self._preview_generation:
            return
        if self._playing or self._path is None:
            return
        self._preview_frames = frame.frame_count
        self._preview_colors = list(frame.colors)
        self._preview_status = (
            "Static · selected preview"
            if frame.frame_count <= 1
            else f"{frame.frame_count} frames · frame 2 preview"
        )
        self._preview_ready = True
        self.previewChanged.emit()

    @Slot(int, str)
    def _previewFailed(self, generation, message):
        if generation != self._preview_generation:
            return
        self._preview_colors = ["#000000"] * 64
        self._tray_colors = []
        self._preview_status = "Preview unavailable"
        self._preview_ready = False
        self.previewChanged.emit()

    @Slot()
    def _previewWorkerFinished(self):
        worker = self.sender()
        if worker in self._preview_workers:
            self._preview_workers.discard(worker)
        if worker is not None:
            worker.deleteLater()

    @Slot()
    def shutdown(self):
        if self._closed:
            return
        self._closed = True
        if self._playback:
            self._poll.stop()
            if self._save_timer.isActive():
                self._save_timer.stop()
                self._flush_settings()
            self._playback.close()
            counts = self._playback.transfer_counts()
            for key, old, new in zip(("frames_rendered", "transfers_ok", "transfer_failures"), self._last_counts, counts):
                self.telemetry.count(key, max(0, new - old))
        self._preview_generation += 1
        for worker in tuple(self._preview_workers):
            worker.requestInterruption()
        for worker in tuple(self._preview_workers):
            worker.wait()
        self._preview_workers.clear()
        if self.crash_journal is not None:
            self.crash_journal.finish(clean=self._uncaught is None, exc=self._uncaught)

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
    parser.add_argument("--tray", action="store_true", help="Start hidden in the system tray")
    parser.add_argument("--benchmark", type=Path, help="Write synthetic QML smoke timing JSON; no HID access")
    args = parser.parse_args(argv)
    if args.benchmark:
        args.smoke = True
    fixture = None
    library_dir = EMOTES_DIR
    if args.benchmark:
        from PIL import Image
        fixture = TemporaryDirectory(prefix="sec2-benchmark-")
        library_dir = Path(fixture.name)
        for i in range(158):
            image = Image.new("RGB", (8, 8), (0, 0, 0))
            for x in range(8):
                image.putpixel((x, (x + i) % 8), ((i * 17) % 256, 255, 80))
            image.save(library_dir / f"Fixture{i:03}.gif")
    started = time.perf_counter()
    if args.smoke and os.name != "nt":
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    # Selecting a Quick Controls style must precede application initialization.
    QQuickStyle.setStyle("Basic")
    configure_windows_app_identity()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Seiren Emote Controller" if is_stable_build(ROOT) else "Seiren Emote Controller — Studio Preview")
    # Parent bridges to QApplication so QML bindings outlive the QQmlEngine.
    model = EmoteLibraryModel(library_dir, parent=app)
    filtered = EmoteFilterModel(model, parent=app)
    state = StudioState(model, smoke=args.smoke)
    state.setParent(app)
    if not args.smoke and not state.crash_journal.available:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning(None, "SEC", "Another SEC session is active or diagnostics cannot be locked. Close the classic application or other Studio instance first.")
        model.shutdown()
        return 1
    services = StudioServices(state, app, smoke=args.smoke)
    previous_hook = sys.excepthook
    def handle_uncaught(kind, exc, tb):
        state._uncaught = exc
        if state.crash_journal is not None:
            try:
                state.crash_journal.checkpoint(exc)
            except (OSError, ValueError):
                pass
        previous_hook(kind, exc, tb)
    sys.excepthook = handle_uncaught
    app.aboutToQuit.connect(services.shutdown)
    app.aboutToQuit.connect(state.shutdown)
    app.aboutToQuit.connect(model.shutdown)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("secemotes", EmoteThumbnailProvider(library_dir))
    engine.warnings.connect(lambda warnings: [
        print("QML: " + warning.toString(), file=sys.stderr) for warning in warnings
    ])
    ctx = engine.rootContext()
    ctx.setContextProperty("libraryModel", model)
    ctx.setContextProperty("libraryFilter", filtered)
    ctx.setContextProperty("studioState", state)
    ctx.setContextProperty("studioServices", services)
    engine.load(QUrl.fromLocalFile(str(QML)))
    if not engine.rootObjects():
        state._uncaught = RuntimeError("QML load failed")
        state.shutdown()
        sys.excepthook = previous_hook
        print("SEC2 QML smoke FAIL: root window could not load", file=sys.stderr)
        return 2
    services.attach(engine.rootObjects()[0], args.tray)
    startup_ms = (time.perf_counter() - started) * 1000
    resize_samples = []
    if args.smoke:
        root = engine.rootObjects()[0]
        title = root.property("title") or ""
        if state.previewVersion not in title or ("(preview)" in title) == state.stableBuild:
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
                for page, object_name in (("settings", "settingsPage"), ("support", "supportPage")):
                    root.setProperty("currentPage", page)
                    app.processEvents()
                    item = root.findChild(QObject, object_name)
                    assert item is not None and item.property("visible"), page
                root.setProperty("currentPage", "library")
                app.processEvents()
                from PySide6.QtWidgets import QMenu
                services.menu = QMenu()
                services._build_tray_menu()
                assert [a.text() for a in services.menu.actions()] == ["Open", "Autostart", "Clear display on exit", "Animated tray", "", "Check for updates", "Exit"]
                old = state.clearOnExit
                state.setSetting("clear_on_exit", not old)
                assert state.clearOnExit != old
                assert services.clear_action.isChecked() == state.clearOnExit
                state.setSetting("clear_on_exit", old)
                seen_columns = set()
                seen_widths = set()
                seen_targets = set()
                for density in range(3):
                    library.setProperty("density", density)
                    for width in (720, 960, 1000, 1249, 1250, 1408, 1920):
                        before = time.perf_counter()
                        root.setProperty("width", width)
                        app.processEvents()
                        resize_samples.append((time.perf_counter() - before) * 1000)
                        view_width = float(grid.property("width"))
                        cols = int(grid.property("columnCount"))
                        cell_width = float(grid.property("cellWidth"))
                        target = int(grid.property("preferredCellWidth"))
                        assert view_width > 100, (width, view_width)
                        assert cols == max(1, math.floor(view_width / target))
                        assert abs(cols * cell_width - view_width) < 0.1
                        assert cell_width >= target or cols == 1
                        seen_columns.add(cols)
                        seen_widths.add(int(root.property("width")))
                        seen_targets.add(target)
                assert len(seen_targets) == 3, seen_targets
                # The native window manager can clamp every requested width
                # to the minimum on small logical screens (e.g. CI at 150%).
                # Validate each actual width above and require real responsive
                # variation only when native resizing can exercise it. The
                # separate offscreen matrix exercises all requested widths.
                constrained = max(seen_widths) - min(seen_widths) < 240
                if os.getenv("QT_QPA_PLATFORM") == "offscreen":
                    assert not constrained, seen_widths
                assert len(seen_columns) >= (2 if constrained else 3), (seen_columns, seen_widths)

                # Manual collapse must reclaim the right panel's width;
                # the lower bar must provide a working Preview affordance.
                panel = root.findChild(QObject, "desktopDevicePanel")
                bar = root.findChild(QObject, "bottomDeviceBar")
                drawer = root.findChild(QObject, "devicePreviewDrawer")
                assert panel is not None and bar is not None and drawer is not None

                root.setProperty("width", 1408)
                root.setProperty("devicePanelOpen", True)
                app.processEvents()
                # Windows may clamp a native window to the available logical
                # screen width at 200% scaling. Exercise the compact layout
                # there instead of requiring an impossible desktop width.
                desktop_available = not bool(root.property("compactDevice"))
                if desktop_available:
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

                device_previews = root.findChildren(QObject, "seirenDevicePreview")
                assert len(device_previews) >= 2
                assert all(int(item.property("pixelCount")) == 64
                           for item in device_previews)

                preview_button = root.findChild(QObject, "previewDeviceButton")
                assert preview_button is not None
                # A 44 DIP hit target and enough width for icon + two labels.
                assert float(preview_button.property("width")) >= 150
                assert float(preview_button.property("height")) >= 40

                # Opening actual popups exercises the custom Basic-style
                # menu delegates, not just their presence in the QML tree.
                root.setProperty("width", 1408)
                root.setProperty("devicePanelOpen", True)
                app.processEvents()
                for name in ("libraryActionsMenu", "sortStudioMenu",
                             "densityStudioMenu", "orientationStudioMenu"):
                    if name == "orientationStudioMenu" and bool(root.property("compactDevice")):
                        assert QMetaObject.invokeMethod(root, "showDevicePreview")
                        app.processEvents()
                    container = (drawer if bool(root.property("compactDevice")) else panel) if name == "orientationStudioMenu" else root
                    menu = container.findChild(QObject, name)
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
                        assert len(ticks) == (4 if name == "orientationStudioMenu" else 3), (name, len(ticks))
                        assert sum(bool(t.property("visible")) for t in ticks) == 1, name
                    assert QMetaObject.invokeMethod(menu, "close"), name
                    app.processEvents()
            except (AssertionError, TypeError, ValueError, RuntimeError) as error:
                import traceback
                traceback.print_exc()
                screen = root.screen()
                print(f"SMOKE context: scale={os.getenv('QT_SCALE_FACTOR')} "
                      f"window={root.property('width')}x{root.property('height')} "
                      f"compact={root.property('compactDevice')} "
                      f"screen={screen.availableGeometry() if screen else None} "
                      f"grid={grid.property('width')} columns={grid.property('columnCount')}",
                      file=sys.stderr)
                print(f"SEC2 QML smoke FAIL: responsive grid {error}", file=sys.stderr)
                app.exit(5)
                return
            if args.benchmark:
                ordered = sorted(resize_samples)
                report = {"version": state.previewVersion, "scale": os.getenv("QT_SCALE_FACTOR", "default"),
                          "fixture_count": 158, "qml_startup_ms": startup_ms, "resize_samples_ms": resize_samples,
                          "resize_p95_ms": ordered[math.ceil(.95 * len(ordered)) - 1],
                          "resize_max_ms": max(ordered),
                          "scope": "synthetic UI event processing; not GPU frame or HID timing"}
                try:
                    args.benchmark.write_text(json.dumps(report, indent=2), encoding="utf-8")
                except OSError:
                    app.exit(6)
                    return
            app.quit()

        QTimer.singleShot(180, verify_layout)
    try:
        result = app.exec()
    except BaseException as exc:
        state._uncaught = exc
        state.shutdown()
        raise
    finally:
        sys.excepthook = previous_hook
    if args.smoke and result == 0:
        print("SEC2 QML smoke PASS")
    if result == 0 and not args.smoke:
        services.launch_update_after_exit()
    return result
