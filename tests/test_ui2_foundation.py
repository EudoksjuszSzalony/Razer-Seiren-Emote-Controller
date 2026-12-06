"""SEC 2.0 metadata-model tests. Kept optional for legacy installer CI."""
import tempfile
import unittest
from pathlib import Path

try:
    from PySide6.QtCore import QCoreApplication, Qt
    from sec2.models import EmoteFilterModel, EmoteLibraryModel
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PySide6 is optional until SEC 2.0 replaces Tkinter")
class StudioFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        for filename in ("Heart.gif", "Smile.png", "Other.WEBP", "ignore.txt"):
            (self.folder / filename).write_bytes(b"mock")
        self.model = EmoteLibraryModel(self.folder)
        self.proxy = EmoteFilterModel(self.model)

    def test_metadata_scan_ignores_non_media(self):
        self.assertEqual(self.model.count, 3)
        self.assertEqual(
            [self.model.entry_at(i).path.name for i in range(self.model.count)],
            ["Heart.gif", "Other.WEBP", "Smile.png"],
        )
        self.assertTrue(self.model.entry_at(0).animated)
        self.assertFalse(self.model.entry_at(1).animated)

    def test_filter_by_type_and_casefolded_name(self):
        self.assertEqual(self.proxy.visibleCount, 3)
        self.proxy.category = "animated"
        self.assertEqual(self.proxy.visibleCount, 1)
        self.proxy.category = "static"
        self.assertEqual(self.proxy.visibleCount, 2)
        self.proxy.query = "sMi"
        self.assertEqual(self.proxy.visibleCount, 1)
        self.proxy.query = "no match"
        self.assertEqual(self.proxy.visibleCount, 0)
        self.assertEqual(self.model.count, 3)

    def test_legacy_numbered_names_are_readable_but_searchable(self):
        from sec2.models import display_emote_name

        self.assertEqual(display_emote_name("003_FaceTongue_A"), "FaceTongue A")
        self.assertEqual(display_emote_name("001_GG"), "GG")
        self.assertEqual(display_emote_name("SimpleName"), "SimpleName")
        (self.folder / "007_DealWithIt_A.gif").write_bytes(b"mock")
        self.model.refresh()
        self.assertEqual(self.model.entry_at(0).name, "DealWithIt A")
        self.proxy.query = "007"
        self.assertEqual(self.proxy.visibleCount, 1)
        self.proxy.query = "deal"
        self.assertEqual(self.proxy.visibleCount, 1)

    def test_sorting_keeps_original_order_available(self):
        (self.folder / "001_Zebra.gif").write_bytes(b"mock")
        (self.folder / "002_Alpha.png").write_bytes(b"mock")
        self.model.refresh()

        def visible_names():
            return [
                self.proxy.data(self.proxy.index(i, 0), self.model.NAME)
                for i in range(self.proxy.rowCount())
            ]

        original = ["Zebra", "Alpha", "Heart", "Other", "Smile"]
        self.assertEqual(visible_names(), original)
        self.proxy.sortMode = "name-asc"
        self.assertEqual(visible_names(), sorted(original, key=str.casefold))
        self.proxy.sortMode = "name-desc"
        self.assertEqual(visible_names(), sorted(original, key=str.casefold, reverse=True))
        self.proxy.sortMode = "default"
        self.assertEqual(visible_names(), original)

    def test_metadata_model_can_handle_more_than_1000_files(self):
        for number in range(1100):
            (self.folder / f"{number:04d}_Synthetic_{number}.png").touch()
        self.model.refresh()
        self.assertEqual(self.model.count, 1103)
        self.proxy.query = "Synthetic"
        self.assertEqual(self.proxy.visibleCount, 1100)
        self.proxy.category = "animated"
        self.assertEqual(self.proxy.visibleCount, 0)
        self.proxy.category = "static"
        self.assertEqual(self.proxy.visibleCount, 1100)

    def test_role_url_is_local_file_url(self):
        index = self.model.index(0, 0)
        self.assertEqual(self.model.data(index, self.model.NAME), "Heart")
        self.assertTrue(self.model.data(index, self.model.URL).startswith("file:///"))
        self.assertIsNone(self.model.data(self.model.index(999, 0), self.model.NAME))

    def test_refresh_updates_model_and_filter(self):
        (self.folder / "Smile.png").unlink()
        self.model.refresh()
        self.assertEqual(self.model.count, 2)
        self.assertEqual(self.proxy.visibleCount, 2)


if __name__ == "__main__":
    unittest.main()
