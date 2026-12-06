"""UI-05 compatibility and lifecycle tests without accessing the user's registry."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import seiren_emote_bridge as bridge
from sec_crash import CrashJournal
from sec_telemetry import SessionTelemetry
try:
    from sec2.services import preview_autostart_command
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False
import support_ipc


@unittest.skipUnless(QT_AVAILABLE, "Qt optional in legacy build")
class StudioLifecycleTests(unittest.TestCase):
    def test_legacy_config_and_unknown_fields_survive(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps({"brightness": .5, "future_setting": "preserve"}))
            with patch.object(bridge, "CONFIG", path):
                cfg = bridge.read_config()
                cfg["clear_on_exit"] = True
                bridge.save_config(cfg)
                saved = json.loads(path.read_text())
            self.assertEqual(saved["future_setting"], "preserve")
            self.assertEqual(saved["brightness"], .5)
            self.assertTrue(saved["clear_on_exit"])

    def test_journal_and_allowlisted_report(self):
        with tempfile.TemporaryDirectory() as directory:
            telemetry = SessionTelemetry()
            telemetry.count("transfers_ok", 12)
            journal = CrashJournal(directory, telemetry)
            self.assertTrue(journal.available)
            try:
                second = CrashJournal(directory, SessionTelemetry())
                self.assertFalse(second.available)
                payload = support_ipc.encode(
                    {"backend": "hid", "connected": True, "playing": True},
                    telemetry.snapshot(), journal.recovered())
                self.assertEqual(json.loads(payload)["telemetry"]["playback.json"]["transfers_ok"], 12)
            finally:
                journal.finish(clean=True)
            self.assertFalse((Path(directory) / "session-active.json").exists())

    def test_preview_autostart_has_tray_argument(self):
        self.assertIn("sec2_preview.py", preview_autostart_command())
        self.assertTrue(preview_autostart_command().endswith("--tray"))
