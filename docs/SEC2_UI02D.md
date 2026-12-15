# SEC 2.0 — UI-02D: menu checkmarks and Preview action styling

Preview build: **1.2.1-2** (incremented `sec2/PREVIEW_BUILD`, not production `VERSION`).
Branch: `develop`. Based on the user's actual 1.2.1-1 Dominator screenshots.

## Fixes

- `StudioMenuItem.qml` explicitly suppresses Qt Quick Controls Basic's built-in
  checkable indicator. Previously it was drawn on top of our content, creating
  a malformed/overlapping green checkmark on the left of the selected entry.
- The selected item now has exactly **one** controlled icon on the right,
  drawn via a dedicated green vector checkmark. The text remains legible;
  selection also uses a restrained surface highlight.
- The bottom-bar `PreviewButton.qml` is now a visually grouped device action:
  a 28-DIP tinted icon tile, small `DEVICE` caption, readable white `Preview`
  title, green directional arrow, and subtle dark-green button background.
  Hit target was increased from 112x38 to **152x44 DIP**.
- Only UI preview QML and icon assets changed. All old functionality for
  toggling the right panel / compact drawer remains unchanged.

## Verification

- `sec2_preview.py --smoke`: seven widths and three tile densities;
  opening all three popup menus, asserting exactly one visible custom check
  and that the native indicator is suppressed; checks the Preview button
  hit-target width and height and panel/drawer switching.
- Full `unittest` regression and pixel-render regression remain required.
- Test results on RCU-OPSL do not replace the real Dominator visual check
  under the user's actual DPI settings.

Do not alter production VERSION 1.2.1, classic Tk UI, HID, updater, media,
config files, support integrations or installer.
