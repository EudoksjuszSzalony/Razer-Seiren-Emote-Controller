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

    def test_dual_license_and_sbom_are_copied(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "package"
            package.mkdir()
            (package / "SeirenEmoteController.exe").write_bytes(b"test")
            entries = [Path("demo.dist-info/licenses/LICENSE.APACHE"),
                       Path("demo.dist-info/licenses/LICENSE.BSD"),
                       Path("demo.dist-info/sboms/sbom.json")]
            for entry in entries:
                path = root / entry
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("test notice")
            dist = Mock()
            from email.message import Message
            m = Message()
            m["Name"] = "demo"
            m["License-Expression"] = "Apache-2.0 OR BSD-3-Clause"
            dist.metadata = m
            dist.version = "1.0"
            dist.files = entries
            dist.locate_file.side_effect = lambda entry: root / entry
            with patch("tools.collect_studio_notices.metadata.distributions", return_value=[dist]):
                collect(package)
            for entry in entries:
                self.assertTrue((package / "Licenses/Python-distributions/demo" / entry).is_file())
