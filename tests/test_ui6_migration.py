"""Regression for shared 1.x data and the explicit stable-build identity."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import seiren_emote_bridge as bridge
from sec2.build_version import preview_version, is_stable_build


class MigrationTests(unittest.TestCase):
    def test_existing_configuration_round_trip_preserves_unknown_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "config.json"
            original = dict(bridge.DEFAULT_CONFIG, brightness=.1, speed=2.0,
                            animated_tray=True, update_check=False,
                            last_emote="108_StopHand.gif", future_option={"keep": True})
            config.write_text(json.dumps(original), encoding="utf-8")
            with patch.object(bridge, "CONFIG", config), patch.object(bridge, "ROOT", root):
                for _ in range(2):
                    loaded = bridge.read_config()
                    bridge.save_config(loaded)
                    self.assertEqual(json.loads(config.read_text()), original)

    def test_stable_marker_uses_production_version(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sec2").mkdir()
            (root / "VERSION").write_text("2.0.0")
            (root / "sec2" / "PREVIEW_BUILD").write_text("8")
            self.assertEqual(preview_version(root), "2.0.0-8")
            (root / "sec2" / "STABLE_BUILD").touch()
            self.assertEqual(preview_version(root), "2.0.0")

    def test_preview_version_cannot_be_promoted_by_marker_alone(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sec2").mkdir()
            (root / "VERSION").write_text("1.2.1")
            (root / "sec2" / "PREVIEW_BUILD").write_text("10")
            (root / "sec2" / "STABLE_BUILD").touch()
            self.assertFalse(is_stable_build(root))
            self.assertEqual(preview_version(root), "1.2.1-10")
