# SEC 2.0 — UI-01 development checkpoint

Status: **development preview only**, not a shipped feature or working HID replacement.

## Sources of truth

- Approved project visual reference: the Razer Next Studio screenshot supplied with
  SEC 2.0 planning (NOT the existing Tkinter screenshot in docs/screenshots).
- Requirements: SEC_2.0_UI_SPEC.md supplied in project sources, revision 1.0.
- Existing SEC 1.2.1 remains the production entry point: seiren_emote_gui.py,
  START_GUI.bat, build_windows.ps1. VERSION stays at 1.2.1.

## Implemented in UI-01

- Separate PySide6 / Qt Quick entry point and QML scene. No shared Tk widgets.
- Centralized QML palette, typography and reusable navigation, cards and buttons.
- Left navigation, library, device panel and a compact layout. Navigation pages
  that are not integrated display honest placeholders.
- Resizable GridView with reuseItems, asynchronous Qt Image thumbnails, three
  density modes and metadata-only filtering. Columns now fill the usable library
  viewport: tile width is recomputed from actual available width, without leaving
  an unused strip along the right side. Changing density/width does not re-scan
  the directory; Qt retains its image cache. This is an UI-02 layout improvement,
  not a measured optimized cache.
- Legacy numbered filenames (e.g. 003_FaceTongue_A) are displayed as readable
  names (FaceTongue A), without renaming any media. Search still matches either
  name or original numeric filename, and tooltip reveals the filename.
- Filter chips use the approved muted green selection rather than a solid neon
  accent, preserving the bright accent for primary actions.
- Sorting supports original filename order, name A–Z, name Z–A. Selected tile
  is tracked by filename so sorting/filtering cannot highlight a different file.
- Library reads the existing Emotes directory. Import PNG/GIF via the established
  media_library function, refresh and Open media folder are available.
- Read-only brightness/speed/orientation shown from real legacy config. Device
  status and playback are **NOT** read from HID yet, and therefore are explicitly
  marked unavailable instead of displaying invented "Connected" / "Playing".
- Native window decorations, Qt scaling and a 720-DIP minimum window width.

## Run locally (Windows)

In the repository root:

    py -3.12 -m venv .venv-ui2
    .\.venv-ui2\Scripts\python.exe -m pip install -r requirements-ui2.txt
    .\.venv-ui2\Scripts\python.exe sec2_preview.py

For offscreen QML load validation (PowerShell):

    $env:QT_QPA_PLATFORM = 'offscreen'
    .\.venv-ui2\Scripts\python.exe sec2_preview.py --smoke
    Remove-Item Env:\QT_QPA_PLATFORM

The smoke check loads QML and probes the library grid at widths from 720 to
1920 DIP for all three densities; it checks column count and full-width fit.

To run model tests:

    .\.venv-ui2\Scripts\python.exe -m unittest tests/test_ui2_foundation.py -v

## Not yet integrated / not claimed

- Playback, live 8×8 RGB data, connection/reconnect, HID transport.
- Import Streamer Companion, Favorites and USM/tray/updater pages.
- A final accurate Seiren Emote SVG and hardware-verified preview.
- Dedicated bounded thumbnail cache, background import worker and benchmark
  results (frame time, p95/p99, GPU, HID jitter, 157/1000+ library performance).
- PyInstaller/Inno Setup integration of QML and Qt DLLs: separate UI-06 task.

The static microphone silhouette contains 64 **unlit** placeholder dots; it does
not report what the physical microphone currently displays.

## Next stages

UI-02: async image/cache workers, real-library resize/FPS stress tests,
scroll position preservation, import and filters UX; UI-03: verified microphone artwork and frame preview; UI-04:
existing playback/HID adapter without changing controller behavior; UI-05/06:
settings, support, tray, updater, installer, migration and regression tests.

Do not alter, erase or move existing user media/configuration as part of the preview.
Do not publish a 2.0 release until the integration and acceptance gates pass.
