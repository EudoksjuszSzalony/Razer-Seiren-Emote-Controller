# SEC 2.0 — UI-02B: pixel-perfect thumbnails and frame metadata

Date: 2026-12-06. Branch: `develop`. Based on the user-approved
`SEC_2.0_UI_SPEC.md` revision 1.0 and first two Dominator GUI screenshots.
Implementation remains a **preview**, not a production HID replacement.

## Changes

- Qt Quick `Image` no longer requests a 64x64 decoded image. It displays the
  actual **8x8 QImage** using `smooth: false`, `mipmap: false`, and
  `antialiasing: false`, so upscaling uses nearest-neighbor and preserves
  sharp pixel boundaries. Card image width is rounded to multiples of 8.
- In Compact / Standard / Large the image size now scales with both available
  tile width and height; increasing card density no longer mostly adds padding.
  The responsive column count and full-width fit from UI-02A remain intact.
- A dedicated `EmoteThumbnailProvider` creates previews in Qt's async image
  loading path. It follows existing SEC 1.x logic: for multi-frame files
  it previews frame **1** (the second frame), composites alpha onto black,
  and resizes with Pillow's `NEAREST`. This avoids black first frames in many
  animated GIFs and is faithful to the 8x8 LED matrix.
- The provider retains at most 256 Python QImages in a lock-protected LRU.
  QML cache keys include filename + mtime_ns + size, so unchanged images can
  be reused on resize, and updated files request new previews.
- `EmoteLibraryModel` reads `PIL.Image.n_frames` **off the GUI thread** in
  an interruptible QThread, emitting batches of up to 24 and applying model
  updates on the GUI thread. Scan results are tied to the scan generation;
  stale results after a refresh are ignored.
- Metadata is cached by `(path, mtime_ns, file size)` and reused across refreshes.
  A one-frame GIF is **Static**, two or more frames are **Animated**.
  The delegate shows actual `N frames`, `Static`, `Reading…`, or `Unreadable`.
  Filters use the same verified count: pending and corrupted files are not
  falsely classified as animated or static.
- Metadata and provider only read existing media; neither writes to the
  user's configuration or library. Legacy Tkinter, HID, update signing, USM,
  installer and `VERSION` are untouched.

## Tests

- `python -m unittest discover -s tests -p test_ui2_foundation.py -v`:
  real one-frame and two-frame Pillow GIF fixtures, PNG/BMP, filtering, sorting,
  unchanged metadata refresh, 1,100+ directory entries, corrupted GIF handling,
  provider native 8x8 pixel colors and LRU bounds.
- `python -m tools.sec2_pixel_smoke` under `QT_QPA_PLATFORM=offscreen`:
  renders an actual Qt Quick window with a two-color 8x8 GIF, enlarged to
  128x128. Samples either side of the central boundary; expected distinct red
  and green without intermediate blended colors. Uses no physical microphone.
- `python sec2_preview.py --smoke` under `QT_QPA_PLATFORM=offscreen`:
  QML loads and geometry checks run for three densities and seven widths.
- Full `python -m unittest discover -s tests -q` for SEC 1.x compatibility.

## Open items

The tests above do not substitute for a Dominator visual/interaction pass with
the real 157-file library and Windows DPI scale actually used.
True frame-time p95/p99, GPU utilization, GUI memory growth and long-list scroll
anchor tests are still open. The provider does not animate all grid thumbnails;
only the static preview is shown to avoid 157 independent GIF timers.
Streaming events, live LED preview and HID remain future stages.
