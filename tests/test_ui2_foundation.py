"""SEC 2.0 metadata and preview tests. Optional until Qt becomes the default UI."""
import tempfile
import time
import unittest
from pathlib import Path

from PIL import Image

try:
    from PySide6.QtCore import QCoreApplication, QSize
    from sec2.models import EmoteFilterModel, EmoteLibraryModel, display_emote_name
    from sec2.thumbnail_provider import EmoteThumbnailProvider
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PySide6 is optional while SEC 1.2.1 ships")
class StudioFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.make_gif(self.folder / "Heart.gif", 2)
        self.make_gif(self.folder / "Single.gif", 1)
        Image.new("RGB", (8, 8), (20, 70, 90)).save(self.folder / "Smile.png")
        Image.new("RGB", (8, 8), (4, 5, 6)).save(self.folder / "Other.bmp")
        (self.folder / "ignore.txt").write_text("not media")
        self.model = EmoteLibraryModel(self.folder, auto_metadata=False)
        self.addCleanup(self.model.shutdown)
        self.proxy = EmoteFilterModel(self.model)
        self.finish_metadata()

    @staticmethod
    def make_gif(path, frames):
        first = Image.new("RGB", (8, 8), (255, 0, 0))
        extra = [Image.new("RGB", (8, 8), (0, 255, 0))
                 for _ in range(frames - 1)]
        first.save(path, format="GIF", save_all=True, append_images=extra,
                   loop=0, duration=100)

    def finish_metadata(self, timeout=5.0):
        self.model.start_metadata_scan()
        until = time.monotonic() + timeout
        while self.model.pendingCount > 0 and time.monotonic() < until:
            self.app.processEvents()
            time.sleep(0.003)
        self.app.processEvents()
        self.assertEqual(self.model.pendingCount, 0, "metadata scan did not finish")

    def get_names(self):
        return [
            self.proxy.data(self.proxy.index(i, 0), self.model.NAME)
            for i in range(self.proxy.rowCount())
        ]

    def test_metadata_scan_ignores_non_media(self):
        self.assertEqual(self.model.count, 4)
        self.assertEqual(
            [self.model.entry_at(i).path.name for i in range(self.model.count)],
            ["Heart.gif", "Other.bmp", "Single.gif", "Smile.png"],
        )
        self.assertTrue(self.model.entry_at(0).animated)
        self.assertEqual(self.model.entry_at(0).frame_count, 2)
        self.assertEqual(self.model.entry_at(2).frame_count, 1)
        self.assertFalse(self.model.entry_at(2).animated)

    def test_static_one_frame_gif_and_search_filters(self):
        self.assertEqual(self.proxy.visibleCount, 4)
        self.proxy.category = "animated"
        self.assertEqual(self.proxy.visibleCount, 1)
        self.assertEqual(self.get_names(), ["Heart"])
        self.proxy.category = "static"
        self.assertEqual(self.proxy.visibleCount, 3)
        self.assertIn("Single", self.get_names())
        self.proxy.query = "sMi"
        self.assertEqual(self.get_names(), ["Smile"])
        self.proxy.query = "no match"
        self.assertEqual(self.proxy.visibleCount, 0)
        self.assertEqual(self.model.count, 4)

    def test_legacy_numbered_names_are_readable_but_searchable(self):
        self.assertEqual(display_emote_name("003_FaceTongue_A"), "FaceTongue A")
        self.assertEqual(display_emote_name("001_GG"), "GG")
        self.make_gif(self.folder / "007_DealWithIt_A.gif", 2)
        self.model.refresh()
        self.finish_metadata()
        self.assertEqual(self.model.entry_at(0).name, "DealWithIt A")
        self.proxy.query = "007"
        self.assertEqual(self.proxy.visibleCount, 1)
        self.proxy.query = "deal"
        self.assertEqual(self.proxy.visibleCount, 1)

    def test_sorting_keeps_original_order_available(self):
        self.make_gif(self.folder / "001_Zebra.gif", 2)
        Image.new("RGB", (8, 8), "cyan").save(self.folder / "002_Alpha.png")
        self.model.refresh()
        self.finish_metadata()
        original = ["Zebra", "Alpha", "Heart", "Other", "Single", "Smile"]
        self.assertEqual(self.get_names(), original)
        self.proxy.sortMode = "name-asc"
        self.assertEqual(self.get_names(), sorted(original, key=str.casefold))
        self.proxy.sortMode = "name-desc"
        self.assertEqual(self.get_names(), sorted(original, key=str.casefold, reverse=True))
        self.proxy.sortMode = "default"
        self.assertEqual(self.get_names(), original)

    def test_metadata_model_can_handle_more_than_1000_files(self):
        for number in range(1100):
            (self.folder / f"{number:04d}_Synthetic_{number}.png").touch()
        self.model.refresh()
        self.assertEqual(self.model.count, 1104)
        self.proxy.query = "Synthetic"
        self.assertEqual(self.proxy.visibleCount, 1100)
        # A file is not 'Static' until a valid one-frame image is verified.
        self.proxy.category = "animated"
        self.assertEqual(self.proxy.visibleCount, 0)
        self.proxy.category = "static"
        self.assertEqual(self.proxy.visibleCount, 0)

    def test_bad_image_is_not_labeled_static(self):
        (self.folder / "Bad.gif").write_bytes(b"not-a-gif")
        self.model.refresh()
        self.finish_metadata()
        bad = next(e for e in self.model._entries if e.path.name == "Bad.gif")
        self.assertEqual(bad.frame_count, 0)
        self.assertFalse(bad.animated)
        self.proxy.category = "static"
        self.assertNotIn("Bad", self.get_names())
        self.proxy.category = "animated"
        self.assertNotIn("Bad", self.get_names())

    def test_refresh_reuses_unchanged_metadata(self):
        before = {e.path.name: e.frame_count for e in self.model._entries}
        self.model.refresh()
        self.assertEqual(self.model.pendingCount, 0)
        self.assertEqual({e.path.name: e.frame_count for e in self.model._entries}, before)
        self.make_gif(self.folder / "New.gif", 2)
        self.model.refresh()
        self.assertEqual(self.model.pendingCount, 1)
        self.finish_metadata()
        self.assertEqual(self.model.count, 5)
        self.assertEqual(self.model.entry_at(1).frame_count, 2)

    def test_role_url_is_versioned_provider_url(self):
        index = self.model.index(0, 0)
        self.assertEqual(self.model.data(index, self.model.NAME), "Heart")
        self.assertIn("image://secemotes/Heart.gif?v=", self.model.data(index, self.model.URL))
        self.assertEqual(self.model.data(index, self.model.FRAMES), 2)
        self.assertIsNone(self.model.data(self.model.index(999, 0), self.model.NAME))

    def test_refresh_updates_model_and_filter(self):
        (self.folder / "Smile.png").unlink()
        self.model.refresh()
        self.assertEqual(self.model.count, 3)
        self.assertEqual(self.proxy.visibleCount, 3)

    def test_pixel_preview_uses_second_frame_and_native_8x8(self):
        provider = EmoteThumbnailProvider(self.folder, capacity=1)
        frame = provider.requestImage("Heart.gif?v=1", QSize(), QSize(128, 128))
        self.assertEqual((frame.width(), frame.height()), (8, 8))
        pixel = frame.pixelColor(4, 4)
        self.assertEqual((pixel.red(), pixel.green(), pixel.blue()), (0, 255, 0))
        still = provider.requestImage("Smile.png?v=1", QSize(), QSize(256, 256))
        self.assertEqual((still.width(), still.height()), (8, 8))
        pixel = still.pixelColor(0, 0)
        self.assertEqual((pixel.red(), pixel.green(), pixel.blue()), (20, 70, 90))
        self.assertEqual(len(provider._cache), 1)
        self.assertTrue(provider.requestImage("../secrets.png", QSize(), QSize()).isNull())


if __name__ == "__main__":
    unittest.main()
