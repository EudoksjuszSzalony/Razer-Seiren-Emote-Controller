import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools.collect_source_notices import install_notices

class SourceNoticeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / "package"
        (self.package / "Licenses").mkdir(parents=True)
        (self.package / "Licenses/build-inventory.json").write_text("{}")
        self.archive = self.root / "source.zip"

    def bundle(self, extra=None):
        files = {"native-notices/" + "x/" * 150 + "LICENSE": b"native",
                 "upstream-notices/qt/COPYING": b"upstream"}
        if extra:
            files.update(extra)
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
            z.writestr("SHA256SUMS.json", json.dumps({
                name: hashlib.sha256(data).hexdigest() for name, data in files.items()}))
        return hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_short_paths_and_origin_manifest(self):
        digest = self.bundle()
        self.assertEqual(install_notices(self.package, self.archive, digest),
                         {"native-notices": 1, "upstream-notices": 1})
        inventory = json.loads((self.package / "Licenses/source-notice-inventory.json").read_text())
        self.assertEqual(len(inventory["origins"]), 2)
        for dest, origin in inventory["origins"].items():
            self.assertLess(len(dest), 120)
            self.assertTrue((self.package / "Licenses" / dest).is_file())

    def test_machine_readable_attribution_preserved(self):
        digest = self.bundle({
            "upstream-notices/qt/src/qt_attribution.json": b'{"Name":"component"}',
            "native-notices/lib/licenseRule.json": b'{"license":"MIT"}',
            "upstream-notices/inventory.json": b'[]',
        })
        counts = install_notices(self.package, self.archive, digest)
        self.assertEqual(counts, {"native-notices": 2, "upstream-notices": 2})
        inventory = json.loads((self.package / "Licenses/source-notice-inventory.json").read_text())
        for origin in ("upstream-notices/qt/src/qt_attribution.json",
                       "native-notices/lib/licenseRule.json"):
            dest = next(k for k, v in inventory["origins"].items() if v == origin)
            self.assertEqual((self.package / "Licenses" / dest).read_bytes(),
                             zipfile.ZipFile(self.archive).read(origin))
        self.assertNotIn("upstream-notices/inventory.json", inventory["origins"].values())

    def test_wrong_archive_hash(self):
        self.bundle()
        with self.assertRaisesRegex(ValueError, "checksum"):
            install_notices(self.package, self.archive, "0" * 64)

    def test_traversal_rejected(self):
        digest = self.bundle({"native-notices/../escape": b"bad"})
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            install_notices(self.package, self.archive, digest)
