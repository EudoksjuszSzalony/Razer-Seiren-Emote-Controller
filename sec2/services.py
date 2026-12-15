"""Qt adapters for existing SEC lifecycle, support and update services."""
from __future__ import annotations

import os
from pathlib import Path
import queue
import subprocess
import shutil
import tempfile
import sys
import threading
import time

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QMessageBox

import sec_update
import seiren_support
import support_ipc
from windows_integration import autostart_enabled, set_autostart, tray_image

ROOT = Path(__file__).resolve().parents[1]
CHECK_INTERVAL = 86400


def preview_autostart_command():
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([sys.executable, "--tray"])
    python = Path(sys.executable)
    if python.stem.lower() == "python" and python.with_name("pythonw.exe").exists():
        python = python.with_name("pythonw.exe")
    return subprocess.list2cmdline([str(python), str(ROOT / "sec2_preview.py"), "--tray"])


def support_command():
    command = [sys.executable]
    if not getattr(sys, "frozen", False):
        command.append(str(ROOT / "sec2_preview.py"))
    return command + ["--support-report-stdin"]


def stable_install_available():
    from sec_update_ui import installed
    from sec2.build_version import is_stable_build
    return is_stable_build(ROOT) and installed()


def icon_from_image(image):
    rgba = image.convert("RGBA")
    qimage = QImage(rgba.tobytes(), rgba.width, rgba.height,
                    rgba.width * 4, QImage.Format.Format_RGBA8888).copy()
    return QIcon(QPixmap.fromImage(qimage))


class StudioServices(QObject):
    changed = Signal()

    def __init__(self, state, app, smoke=False):
        super().__init__(app)
        self.state = state
        self.app = app
        self.smoke = smoke
        self.window = None
        self.tray = None
        self.menu = None
        self.quitting = False
        self.support_process = None
        self._update_busy = False
        self._update_text = "Not checked"
        self._update_version = ""
        self._staged = None
        self._restart_tray = False
        self._next_check = 0
        self._queue = queue.Queue()
        self._autostart = False
        self._tray_colors = None
        if not smoke:
            try:
                self._autostart = autostart_enabled()
            except OSError:
                pass
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)

    def attach(self, window, tray_only=False):
        self.window = window
        if self.smoke:
            return
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setWindowIcon(icon_from_image(tray_image()))
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(icon_from_image(tray_image()), self)
            self.tray.setToolTip("Seiren Emote Controller — Studio")
            self.menu = QMenu()
            self._build_tray_menu()
            self.tray.setContextMenu(self.menu)
            self.tray.activated.connect(self._activated)
            self.tray.show()
            self.state.previewChanged.connect(self._refresh_tray)
            self.state.statusChanged.connect(self._refresh_tray)
        if tray_only and self.tray is not None:
            window.hide()
        else:
            window.show()
        self._next_check = time.time() + 3
        self.state.statusChanged.connect(self._settings_changed)
        self._automatic_enabled = self.state._config["update_check"]
        self.timer.start()
        self.changed.emit()

    def _build_tray_menu(self):
        open_action = self.menu.addAction("Open", self.showWindow)
        self.menu.setDefaultAction(open_action)
        self.autostart_action = self.menu.addAction("Autostart")
        self.autostart_action.setCheckable(True)
        self.autostart_action.setEnabled(self.autostartAvailable)
        self.autostart_action.triggered.connect(self.setAutostart)
        self.clear_action = self.menu.addAction("Clear display on exit")
        self.clear_action.setCheckable(True)
        self.clear_action.triggered.connect(lambda checked: self.state.setSetting("clear_on_exit", checked))
        self.animated_action = self.menu.addAction("Animated tray")
        self.animated_action.setCheckable(True)
        self.animated_action.triggered.connect(lambda checked: self.state.setSetting("animated_tray", checked))
        self.menu.addSeparator()
        self.update_action = self.menu.addAction("Check for updates", self._check_from_tray)
        self.menu.addAction("Exit", self.quit)
        self.menu.aboutToShow.connect(self._sync_tray_menu)
        self.state.statusChanged.connect(self._sync_tray_menu)
        self.changed.connect(self._sync_tray_menu)
        self._sync_tray_menu()

    def _check_from_tray(self):
        self.showWindow()
        self.window.setProperty("currentPage", "settings")
        self.checkUpdates()

    def _sync_tray_menu(self):
        self.autostart_action.setChecked(self.autostart)
        self.clear_action.setChecked(self.state.clearOnExit)
        self.animated_action.setChecked(self.state.animatedTray)
        self.update_action.setEnabled(not self.updateBusy)

    def _settings_changed(self):
        enabled = self.state._config["update_check"]
        if enabled and not self._automatic_enabled:
            self._next_check = 0
        self._automatic_enabled = enabled

    def _activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.showWindow()

    def _refresh_tray(self):
        if self.tray is None:
            return
        colors = tuple(self.state.trayColors) if self.state._config.get("animated_tray") and self.state.previewReady and self.state.playing else ()
        if colors == self._tray_colors:
            return
        self._tray_colors = colors
        from PIL import Image
        from windows_integration import emote_tray_image
        if colors:
            image = Image.new("RGB", (8, 8))
            image.putdata([tuple(bytes.fromhex(c[1:])) for c in colors])
            self.tray.setIcon(icon_from_image(emote_tray_image(image)))
        else:
            self.tray.setIcon(icon_from_image(tray_image()))

    @Property(bool, notify=changed)
    def hideOnClose(self):
        return self.tray is not None and not self.quitting

    @Slot()
    def showWindow(self):
        if self.window is not None:
            self.window.showNormal()
            self.window.raise_()
            self.window.requestActivate()

    @Slot()
    def quit(self):
        self.quitting = True
        self.app.quit()

    def launch_update_after_exit(self):
        if self._staged is None:
            return
        directory, manifest = self._staged
        self._staged = None
        try:
            if not self.canInstallUpdates:
                raise ValueError("Not a stable installation")
            signed = sec_update.validate_manifest((directory / sec_update.MANIFEST).read_bytes(),
                (directory / sec_update.SIGNATURE).read_bytes(), sec_update.current_version(),
                expected=manifest["version"])
            sec_update.verify_file(directory / signed["asset"], signed)
            command = [str(directory / "SECUpdateHelper.exe"), str(os.getpid()),
                       str(Path(sys.executable).resolve().parent), "--restart"]
            if self._restart_tray:
                command.append("--tray")
            subprocess.Popen(command, cwd=str(directory), close_fds=True,
                             env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)
            QMessageBox.warning(None, "SEC Update", "Verified update could not be started.")

    def shutdown(self):
        self.timer.stop()
        if self.tray is not None:
            self.tray.hide()

    @Property(bool, notify=changed)
    def autostart(self):
        return self._autostart

    @Property(bool, constant=True)
    def autostartAvailable(self):
        return os.name == "nt" and not self.smoke

    @Slot(bool)
    def setAutostart(self, enabled):
        if not self.autostartAvailable:
            return
        # The production registration is shared; replacing it is explicit.
        if enabled and not self.canInstallUpdates and QMessageBox.question(None, "Windows autostart",
                "Start Studio Preview instead of the classic application at sign-in?") != QMessageBox.StandardButton.Yes:
            self.changed.emit()
            return
        try:
            set_autostart(enabled, command=preview_autostart_command())
            self._autostart = autostart_enabled()
        except (OSError, RuntimeError):
            self.state._status = "Could not change autostart"
            self.state.statusChanged.emit()
        self.changed.emit()

    @Property(bool, constant=True)
    def canInstallUpdates(self):
        return stable_install_available() and not self.smoke

    @Slot()
    def installUpdate(self):
        if not self.canInstallUpdates or self._update_busy or not self._update_version:
            return
        if self.support_process is not None and self.support_process.poll() is None:
            QMessageBox.warning(None, "SEC Update", "Close the support report first.")
            return
        version = self._update_version
        if QMessageBox.question(None, "SEC Update", "Download and install SEC " + version +
                "? The application will restart.") != QMessageBox.StandardButton.Yes:
            return
        self._update_busy = True
        self._update_text = "Downloading and verifying SEC " + version
        self.changed.emit()

        def worker():
            directory = None
            try:
                directory = Path(tempfile.mkdtemp(prefix="SEC-update-"))
                manifest = sec_update.stage(version, sec_update.current_version(), directory)
                shutil.copyfile(Path(sys.executable).resolve().parent / "SECUpdateHelper.exe",
                                directory / "SECUpdateHelper.exe")
                self._queue.put(("staged", directory, manifest))
            except Exception as exc:
                if directory is not None:
                    shutil.rmtree(directory, ignore_errors=True)
                self._queue.put(("stage_error", type(exc).__name__, None))
        threading.Thread(target=worker, daemon=True, name="SEC2-UpdateDownload").start()

    @Property(str, notify=changed)
    def updateText(self):
        return self._update_text

    @Property(bool, notify=changed)
    def updateBusy(self):
        return self._update_busy

    @Property(bool, notify=changed)
    def updateAvailable(self):
        return bool(self._update_version)

    @Slot()
    def checkUpdates(self):
        if self.smoke or self._update_busy:
            return
        self._update_busy = True
        self._update_text = "Checking for updates…"
        self._next_check = time.time() + CHECK_INTERVAL
        self.changed.emit()

        def worker():
            try:
                self._queue.put(("checked", sec_update.latest(sec_update.current_version()), None))
            except Exception as exc:
                self._queue.put(("checked", None, type(exc).__name__))
        threading.Thread(target=worker, daemon=True, name="SEC2-UpdateCheck").start()

    def tick(self):
        try:
            kind, version, error = self._queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self._update_busy = False
            if kind == "staged":
                if self.support_process is not None and self.support_process.poll() is None:
                    shutil.rmtree(version, ignore_errors=True)
                    self._update_text = "Close the support report and retry."
                    self.changed.emit()
                    return
                self._staged = (version, error)
                self._restart_tray = self.window is not None and not self.window.isVisible()
                self.quit()
                return
            if kind == "stage_error":
                self._update_text = "Update blocked: " + version
                self.changed.emit()
                return
            self._update_version = version or ""
            self._update_text = ("Check failed: " + error if error else
                                 "SEC " + version + " available" if version else "Up to date")
            if version and self.state._config["update_check"] and self.tray is not None:
                self.tray.showMessage("SEC update available", "Version " + version +
                                      " is available. Open Settings for details.")
            self.changed.emit()
        if self.state._config["update_check"] and time.time() >= self._next_check:
            self.checkUpdates()

    @Slot()
    def openReleases(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl("https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller/releases"))

    @Property(bool, notify=changed)
    def previousDiagnostics(self):
        return self.state.crash_journal is not None and self.state.crash_journal.recovered() is not None

    @Slot()
    def discardDiagnostics(self):
        if self.previousDiagnostics and QMessageBox.question(None, "Diagnostics",
                "Delete previous-session diagnostics?") == QMessageBox.StandardButton.Yes:
            self.state.crash_journal.discard()
            self.changed.emit()

    @Slot(str)
    def openSupportLink(self, name):
        if name in ("community", "discussions", "docs"):
            seiren_support.open_link(name)

    @Slot()
    def reportBug(self):
        if self.smoke or (self.support_process is not None and self.support_process.poll() is None):
            return
        snapshot = seiren_support.diagnostic_snapshot(
            backend=self.state._config["backend"],
            connected=self.state.deviceStatus == "Connected", playing=self.state.playing)
        try:
            payload = support_ipc.encode(snapshot, self.state.telemetry.snapshot(),
                                         self.state.crash_journal.recovered())
            process = subprocess.Popen(support_command(), stdin=subprocess.PIPE,
                                       env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
            self.support_process = process
        except (OSError, ValueError):
            QMessageBox.warning(None, "Report a bug", "Could not open support window.")
            return

        def deliver():
            try:
                with process.stdin as pipe:
                    pipe.write(payload)
            except OSError:
                pass
        threading.Thread(target=deliver, daemon=True, name="SEC2-SupportSnapshot").start()
