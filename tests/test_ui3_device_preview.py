"""UI-03 selected-emote preview uses the same render transform as SEC 1.x."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image
try:
    from sec2.device_preview import render_preview, preview_and_tray_colors, preview_gain
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "Qt optional in legacy build")
class DevicePreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def test_static_preview_applies_brightness_without_blending(self):
        image = Image.new("RGB", (8, 8), (0, 0, 0))
        image.putpixel((0, 0), (255, 0, 0))
        image.putpixel((7, 7), (0, 255, 0))
        path = self.folder / "Corners.png"
        image.save(path)

        preview = render_preview(path, brightness=0.5, transform="flip_v")
        self.assertEqual(preview.frame_count, 1)
        self.assertEqual(len(preview.colors), 64)
        self.assertEqual(preview.colors[0], "#BA0000")
        self.assertEqual(preview.colors[-1], "#00BA00")

    def test_preview_floor_and_full_brightness_tray(self):
        frame = Image.new("RGB", (8, 8), (255, 128, 0))
        self.assertAlmostEqual(preview_gain(.1), .35)
        dim, tray = preview_and_tray_colors(frame, .1, "flip_v")
        bright, tray_full = preview_and_tray_colors(frame, 1, "flip_v")
        self.assertEqual(dim[0][:3], "#59")
        self.assertEqual(bright[0][:3], "#FF")
        self.assertGreater(int(bright[0][3:5], 16), 128)
        self.assertEqual(tray, tray_full)
        self.assertEqual(tray[0], "#FF8000")
        black, _ = preview_and_tray_colors(Image.new("RGB", (8, 8)), .1, "flip_v")
        self.assertEqual(set(black), {"#000000"})

    def test_orientation_matches_existing_backend_transform(self):
        image = Image.new("RGB", (8, 8), (0, 0, 0))
        image.putpixel((0, 0), (255, 0, 0))
        image.putpixel((7, 7), (0, 255, 0))
        path = self.folder / "Rotate.png"
        image.save(path)

        preview = render_preview(path, brightness=1.0, transform="rotate180")
        self.assertEqual(preview.colors[7], "#FF0000")
        self.assertEqual(preview.colors[56], "#00FF00")

    def test_animated_preview_matches_library_second_frame_policy(self):
        first = Image.new("RGB", (8, 8), (255, 0, 0))
        second = Image.new("RGB", (8, 8), (0, 0, 255))
        path = self.folder / "Animated.gif"
        first.save(
            path,
            format="GIF",
            save_all=True,
            append_images=[second],
            duration=[100, 100],
            loop=0,
        )

        preview = render_preview(path, brightness=1.0, transform="normal")
        self.assertEqual(preview.frame_count, 2)
        self.assertTrue(all(color == "#0000FF" for color in preview.colors))


if __name__ == "__main__":
    unittest.main()
