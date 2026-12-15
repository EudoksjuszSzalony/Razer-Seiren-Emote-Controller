"""Preview build identifier is independent from signed production VERSION."""
from pathlib import Path
import tempfile
import unittest

from sec2.build_version import preview_version


class PreviewVersionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "sec2").mkdir()
        (self.root / "VERSION").write_text("1.2.1\n", encoding="utf-8")

    def test_build_numbers_are_positive_and_unbounded(self):
        for number in (1, 2, 10000001):
            (self.root / "sec2" / "PREVIEW_BUILD").write_text(
                str(number) + "\n", encoding="utf-8"
            )
            self.assertEqual(preview_version(self.root), f"1.2.1-{number}")
        self.assertEqual((self.root / "VERSION").read_text().strip(), "1.2.1")

    def test_invalid_build_number_is_rejected(self):
        for invalid in ("0", "-1", "abc", ""):
            (self.root / "sec2" / "PREVIEW_BUILD").write_text(
                invalid, encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                preview_version(self.root)

    def test_repository_has_development_suffix(self):
        repository_root = Path(__file__).resolve().parents[1]
        production = (repository_root / "VERSION").read_text().strip()
        build = int((repository_root / "sec2" / "PREVIEW_BUILD").read_text().strip())
        self.assertGreaterEqual(build, 1)
        self.assertEqual(preview_version(repository_root), f"{production}-{build}")


if __name__ == "__main__":
    unittest.main()
