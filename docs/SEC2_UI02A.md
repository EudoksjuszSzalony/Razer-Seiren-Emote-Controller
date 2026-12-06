# SEC 2.0 — UI-02A: responsive library and visual polish

Date: 2026-12-06. Development branch: `develop`. This is a follow-up to
`docs/SEC2_UI01.md` and the approved `SEC_2.0_UI_SPEC.md` revision 1.0.

## Why this iteration

A screenshot from the first running Qt preview was compared with the accepted
Razer Next Studio concept. The app already displayed the 157-emote library and
the user reported that the severe resize stutter had disappeared. The visible
gap to the right of fixed-width emote cards remained, and the original numbered
filenames cluttered the captions.

## Changes

- `GridView` derives a column count from its **actual viewport width** and the
  chosen density (Compact / Standard / Large); `cellWidth = width / columns`.
  This fills the usable width without a trailing, unused card-sized strip.
- Card delegate reuse, asynchronous image loading and fixed `sourceSize` remain
  active. A window resize does not call `EmoteLibraryModel.refresh()` and does
  not decode every image in Python.
- Captions hide legacy numeric prefixes (e.g. `003_FaceTongue_A.gif` becomes
  `FaceTongue A`). Original files and sort keys are unchanged; searching by
  either display name or original numeric basename works, and hover reveals
  the complete filename.
- Filter chips now use muted green selected backgrounds, reserving the bright
  Razer green for primary actions. Card labels/spacing improved.
- Functional sort menu: Default (original filename order), Name A–Z,
  Name Z–A. Selected card is identified by its filename rather than the
  proxy index, so sorting does not change the visually selected media.
- The sorting control is hidden when available library width is too small
  to avoid crowding the filter toolbar; the default sort remains active.

## Checks performed on RCU-OPSL

- `sec2_preview.py --smoke` PASS: QML loads; responsive grid formula is
  asserted for widths 720, 960, 1000, 1249, 1250, 1408, 1920 DIP, at all
  three densities. This is a functional geometry check, not an FPS benchmark.
- `unittest discover -s tests -q`: all 123 tests PASS, including a metadata-only
  model test with 1,100 additional synthetic PNG filenames and sorting tests.
- The user reported visual smoothness on Dominator for the previous revision;
  the new code still requires a Dominator visual/resize check. No measured
  GPU/CPU/frame-time claim is made.

## Remaining work (UI-02/UI-03)

- Actual benchmark: 157 real emotes and synthetic 1,000+ items during resize
  and scrolling, including p95/p99 frame times and memory growth.
- Thumbnail-cache policy and import worker (import still runs on GUI thread).
- File metadata (GIF frame count) should be obtained asynchronously before
  replacing the current Animated/Static label; do **not** make delegates
  synchronously decode images on every resize.
- Scroll anchor after changes in column count needs verification with long lists.
- Favorites need storage and filtering; no pretend functionality in preview.
- Device silhouette and blank LED dots remain explicitly **non-live** until
  UI-03 artwork and UI-04 HID/playback integration. Do not show fake Connected
  or Now Playing states.

Production v1.2.1 launcher, `VERSION`, installer, update signing, USM,
existing media/configuration paths and Tk fallback are unchanged.
