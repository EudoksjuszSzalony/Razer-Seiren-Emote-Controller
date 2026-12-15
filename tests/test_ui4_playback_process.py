"""Playback continues without polling the GUI; stop and restart use the same device."""
import tempfile
import time
import unittest
from pathlib import Path

from PIL import Image
import seiren_emote_bridge as bridge
try:
    from sec2.playback import PlaybackWorker
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


class FakeDevice:
    def __init__(self, log):
        self.log = Path(log)

    def set_colors(self, colors, fast=True):
        with self.log.open("a", encoding="utf-8") as handle:
            handle.write(str(colors[0]) + "\n")

    def disconnect(self):
        pass


class FakeConnector:
    def __init__(self, log):
        self.log = log

    def __call__(self, backend):
        device = FakeDevice(self.log)
        return device, tuple_rgb, device


def tuple_rgb(r, g, b):
    return r, g, b


@unittest.skipUnless(QT_AVAILABLE, "Qt optional in legacy build")
class PlaybackProcessTests(unittest.TestCase):
    def test_playback_without_gui_poll_and_stop_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "animation.gif"
            log = Path(tmp) / "writes.txt"
            first = Image.new("RGB", (8, 8), "red")
            second = Image.new("RGB", (8, 8), "blue")
            first.save(path, save_all=True, append_images=[second], duration=70, loop=0)
            cfg = dict(bridge.DEFAULT_CONFIG, brightness=.1)
            worker = PlaybackWorker(cfg, FakeConnector(str(log)))
            worker.start()
            try:
                worker.submit(path, 1, cfg)
                limit = time.monotonic() + 10
                while time.monotonic() < limit:
                    snapshot = worker.poll()
                    if snapshot[2]:
                        self.assertIn(snapshot[4][0], ("#590000", "#000059"))
                        self.assertIn(snapshot[6][0], ("#FF0000", "#0000FF"))
                        break
                    time.sleep(.02)
                else:
                    self.fail("Playback never started")
                before = len(log.read_text().splitlines())
                time.sleep(.55)  # no GUI polling at all
                after = len(log.read_text().splitlines())
                self.assertGreaterEqual(after - before, 4)
                worker.submit(None, 2, cfg)
                limit = time.monotonic() + 3
                while time.monotonic() < limit:
                    snap = worker.poll()
                    if snap[0] == 2 and not snap[2]:
                        break
                    time.sleep(.02)
                else:
                    self.fail("Stop was not acknowledged")
                self.assertEqual(log.read_text().splitlines()[-1], "(0, 0, 0)")
                worker.submit(path, 3, cfg)
                limit = time.monotonic() + 3
                while time.monotonic() < limit:
                    snap = worker.poll()
                    if snap[0] == 3 and snap[2]:
                        break
                    time.sleep(.02)
                else:
                    self.fail("Restart was not acknowledged")
            finally:
                worker.close()
