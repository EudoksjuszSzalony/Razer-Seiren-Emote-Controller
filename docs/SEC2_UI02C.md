# SEC 2.0 — UI-02C: Razer Next menus, collapsible preview and preview-build identity

Date: 2026-12-06. Branch: `develop`. Based on `SEC_2.0_UI_SPEC.md`
revision 1.0, especially sections 2.2, 4 and 5, plus the user-provided
screenshots of the Compact/Standard/Large density menus.

## Delivered

- Replaced default Basic-style menu popups with two reusable QML components:
  `StudioMenu.qml` and `StudioMenuItem.qml`. All library actions, sort options
  and tile-size options use the same Obsidian/Razer Next palette, border radius,
  hover/focus state and accent-colored selection marker.
- Moved the library-actions ellipsis next to `+ Add emote` in the header;
  removed it from the search row. Existing Open media folder and Refresh
  actions remain operational. Streamer Companion remains explicitly disabled
  until its classic implementation is connected to the Qt UI.
- Replaced the distant little `»` button with a visible panel-collapse icon
  immediately next to `Device preview` on the **device panel itself**.
- Manually hiding the right panel recovers its width for the emote grid,
  showing a compact bottom device bar even in a full-width window.
- At widths below 1000 DIP, the panel becomes a bottom bar automatically.
  A prominent styled `Preview` control restores the side panel on wide screens
  or opens a right-side Qt `Drawer` on narrow screens. The drawer can be closed
  through the panel button, Escape, or a click outside it.
- Bottom bar shows microphone identity, an honest preview/HID-inactive label
  and read-only brightness and speed indicators sourced from existing config.
  It never invents connectivity, playback state or active HID control.
- Added separate `sec2/PREVIEW_BUILD`, starting at `1`, and a pure
  `preview_version()` helper. The preview title and bottom of the navigation
  display `1.2.1-1`. Each subsequent preview iteration increments this
  **integer**; do not change production `VERSION` or updater semantics.

## Tests

- `sec2_preview.py --smoke`: Qt QML import, geometry at seven widths and
  three card densities, desktop manual collapse/expand, narrow-width drawer
  open/close and opening all three styled popup menus.
- `tests/test_ui2_preview_version.py`: positive build sequence including
  a large integer, invalid/zero build rejection, main `VERSION` untouched.
- `python -m unittest discover -s tests -q`: full regression (legacy tests
  continue to run even when PySide6 is absent, with Qt-only tests skipped).
- Retain `python -m tools.sec2_pixel_smoke` for pixel-render regression.

## Notes / future

- Panel visibility is session state at present. Persistence of preview layout
  and tile density in separate UI preferences is a future UI settings task.
- The current mic silhouette and inactive playback controls are placeholders;
  UI-03/UI-04 must use real device/backend data, without pretending connected.
- Exact visual appearance, touch/keyboard interactions and performance remain
  subject to testing on Dominator at real Windows DPI.

No changes to Tkinter GUI, HID backend, user media, config semantics,
support, updater, build/installer or release version.
