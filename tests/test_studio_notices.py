import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tools.collect_studio_notices import collect


class TestStudioNotices(unittest.TestCase):
    def test_bundle_hashes_binary_and_copies_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SeirenEmoteController.exe").write_bytes(b"test")
            with patch("tools.collect_studio_notices.metadata.distributions", return_value=[]):
                collect(root)
            inventory = json.loads((root / "Licenses/build-inventory.json").read_text())
            self.assertEqual(inventory["packaged_binaries"][0]["path"], "SeirenEmoteController.exe")
            self.assertEqual(len(inventory["packaged_binaries"][0]["sha256"]), 64)
            self.assertTrue((root / "Licenses/LGPL-3.0.txt").is_file())
            self.assertTrue((root / "Licenses/GPL-3.0.txt").is_file())
            with self.assertRaises(FileExistsError):
                collect(root)
