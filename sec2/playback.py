"""Single-owner playback process, isolated from Qt and the GUI Python GIL."""
from __future__ import annotations

import multiprocessing as mp
from queue import Empty, Full
import time
import seiren_emote_bridge as bridge
from sec2.device_preview import preview_and_tray_colors


class PlaybackWorker:
    """Bounded IPC: GUI never waits for a frame or a HID operation."""
    def __init__(self, config, connector=bridge.connect_backend):
        ctx = mp.get_context("spawn")
        self.commands = ctx.Queue(maxsize=1)
        self.results = ctx.Queue(maxsize=1)
        self.closing = ctx.Event()
        self.clear_on_exit = ctx.Value("b", bool(config.get("clear_on_exit")))
        # Single writer, read-only GUI snapshots. No per-frame IPC backlog.
        self.counters = ctx.Array("Q", 3, lock=True)
        self.last_counts = (0, 0, 0)
        self.process = ctx.Process(target=run_playback, args=(
            dict(config), connector, self.commands, self.results, self.closing, self.counters, self.clear_on_exit), daemon=True)
        self.pending = None
        self.snapshot = (0, "Connecting", False, "", [], 0, [])

    def start(self):
        self.process.start()

    def submit(self, path, generation, config):
        self.clear_on_exit.value = bool(config.get("clear_on_exit"))
        self.pending = (path, generation, dict(config))
        self.flush()

    def flush(self):
        if self.pending is not None:
            try:
                self.commands.put_nowait(self.pending)
                self.pending = None
            except Full:
                pass

    def poll(self):
        self.flush()
        try:
            while True:
                self.snapshot = self.results.get_nowait()
        except Empty:
            pass
        if not self.process.is_alive():
            return (self.snapshot[0], "Playback process stopped", False, "", [], 0, [])
        return self.snapshot

    def transfer_counts(self):
        lock = self.counters.get_lock()
        if lock.acquire(timeout=.01):
            try:
                self.last_counts = tuple(self.counters[:])
            finally:
                lock.release()
        return self.last_counts

    def close(self):
        self.closing.set()
        self.process.join(3)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(2)
        for queue in (self.commands, self.results):
            queue.cancel_join_thread()
            queue.close()


def run_playback(config, connector, commands, results, closing, counters, clear_on_exit):
    results.cancel_join_thread()
    request = (None, 0, config)

    last_result = None
    last_publish = 0.0

    def publish(status, playing=False, name="", colors=(), count=0, tray_colors=()):
        nonlocal last_result, last_publish
        result = (generation, status, playing, name, list(colors), count, list(tray_colors))
        now = time.monotonic()
        if result == last_result and now - last_publish < .1:
            return
        last_result, last_publish = result, now
        try:
            results.put_nowait(result)
        except Full:
            # A stalled window must not slow physical output.
            try:
                results.get_nowait()
                results.put_nowait(result)
            except (Empty, Full):
                pass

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
    cfg = config
    generation = 0
    try:
        while not closing.is_set():
            try:
                while True:
                    request = commands.get_nowait()
            except Empty:
                pass
            path, generation, cfg = request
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
                        publish("Cannot decode emote")
            if device is None and now >= retry:
                try:
                    device, rgb, client = connector(cfg["backend"])
                    previous = None
                    deadline = 0
                    had_playback = False
                except Exception:
                    publish("Disconnected — retrying")
                    retry = now + 3
            if device is None:
                publish("Disconnected — retrying")
            if device is not None:
                try:
                    if frames:
                        changed = cfg != last_config
                        if now >= deadline or changed:
                            if now >= deadline and deadline:
                                index = (index + 1) % len(frames)
                            frame, duration = frames[index]
                            values = bridge.rgb_image_to_values(frame, cfg["brightness"], cfg["transform"], cfg["snake"])
                            with counters.get_lock():
                                counters[0] += 1
                            if values != previous or now - last_write >= 2:
                                device.set_colors([rgb(*v) for v in values], fast=True)
                                with counters.get_lock():
                                    counters[1] += 1
                                previous = values
                                last_write = now
                            had_playback = True
                            preview, tray = preview_and_tray_colors(frame, cfg["brightness"], cfg["transform"])
                            publish("Connected", True, path.stem, preview, len(frames), tray)
                            # Include transport and processing time in the frame period.
                            deadline = max(now + max(.05, duration / cfg["speed"]), time.monotonic())
                    else:
                        if had_playback:
                            device.set_colors([rgb(0, 0, 0)] * 64, fast=True)
                            previous = [(0, 0, 0)] * 64
                            had_playback = False
                        publish("Connected")
                    last_config = cfg
                except Exception:
                    with counters.get_lock():
                        counters[2] += 1
                    try:
                        client.disconnect()
                    except Exception:
                        pass
                    device = client = None
                    retry = time.monotonic() + 3
                    publish("Disconnected — retrying")
            closing.wait(.005)
    finally:
        if client is not None:
            try:
                if clear_on_exit.value:
                    device.set_colors([rgb(0, 0, 0)] * 64, fast=True)
                client.disconnect()
            except Exception:
                pass
