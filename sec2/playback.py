"""Single-owner device playback thread; GUI sends latest desired state."""
from __future__ import annotations

import threading
import time
from PySide6.QtCore import QThread
import seiren_emote_bridge as bridge
from sec2.device_preview import frame_colors


class PlaybackWorker(QThread):
    def __init__(self, config, connector=bridge.connect_backend):
        super().__init__()
        self.config = dict(config)
        self.connector = connector
        self.lock = threading.Lock()
        self.wake = threading.Event()
        self.request = (None, 0, dict(config))
        self.snapshot = ("Connecting", False, "", [], 0)
        self.closing = False

    def submit(self, path, generation, config):
        with self.lock:
            self.request = (path, generation, dict(config))
        self.wake.set()

    def publish(self, status, playing=False, name="", colors=(), count=0):
        with self.lock:
            self.snapshot = (status, playing, name, list(colors), count)

    def close(self):
        self.closing = True
        self.wake.set()
        self.wait()

    def run(self):
        client = device = None
        frames = []
        loaded = -1
        index = 0
        previous = None
        deadline = 0
        retry = 0
        last_config = None
        last_write = 0
        had_playback = False
        try:
            while not self.closing:
                self.wake.clear()
                with self.lock:
                    path, generation, cfg = self.request
                now = time.monotonic()
                if generation != loaded:
                    loaded = generation
                    frames = []
                    index = 0
                    deadline = 0
                    previous = None
                    if path:
                        try:
                            frames = list(bridge.get_frames(path))
                        except Exception:
                            self.publish("Cannot decode emote")
                if device is None and now >= retry:
                    try:
                        device, rgb, client = self.connector(cfg["backend"])
                        previous = None
                        deadline = 0
                        had_playback = False
                    except Exception:
                        self.publish("Disconnected — retrying")
                        retry = now + 3
                if device is not None:
                    try:
                        if frames:
                            changed = cfg != last_config
                            if now >= deadline or changed:
                                if now >= deadline and deadline:
                                    index = (index + 1) % len(frames)
                                frame, duration = frames[index]
                                values = bridge.rgb_image_to_values(frame, cfg["brightness"], cfg["transform"], cfg["snake"])
                                if values != previous or now - last_write >= 2:
                                    device.set_colors([rgb(*v) for v in values], fast=True)
                                    previous = values
                                    last_write = now
                                had_playback = True
                                self.publish("Connected", True, path.stem, frame_colors(frame, cfg["brightness"], cfg["transform"]), len(frames))
                                deadline = time.monotonic() + max(.05, duration / cfg["speed"])
                        else:
                            if had_playback:
                                device.set_colors([rgb(0, 0, 0)] * 64, fast=True)
                                previous = [(0, 0, 0)] * 64
                                had_playback = False
                            self.publish("Connected")
                        last_config = cfg
                    except Exception:
                        try:
                            client.disconnect()
                        except Exception:
                            pass
                        device = client = None
                        retry = time.monotonic() + 3
                        self.publish("Disconnected — retrying")
                self.wake.wait(.025)
        finally:
            if client is not None:
                try:
                    if cfg.get("clear_on_exit"):
                        device.set_colors([rgb(0, 0, 0)] * 64, fast=True)
                    client.disconnect()
                except Exception:
                    pass
