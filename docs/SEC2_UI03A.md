# SEC 2.0 — UI-03A: faithful Seiren Emote selection preview

Preview build: **1.2.1-3**. Branch: `develop`.
Basis: accepted `SEC_2.0_UI_SPEC.md` revision 1.0, especially section 4,
plus Razer Seiren Emote support/manual imagery checked before redrawing.
The device artwork in SEC remains an original simplified vector composition;
no vendor product image is bundled or copied into the application.

## Delivered

- Replaced the generic microphone silhouette with a Seiren Emote-oriented
  front view: upper grille/capsule, lower cylindrical body, support rod,
  mount and round desk base. The display is embedded behind the grille,
  not drawn as a fictional LCD or protruding module.
- The grille texture is a single cached SVG pattern. The LED overlay remains
  exactly **64 independent QML pixels** (8 x 8), as required by UI-03.
- Clicking an emote tile now updates a selected-emote preview in the device
  panel. The operation is asynchronous and does not initialize HID.
- Preview rendering reuses SEC 1.x's `rgb_image_to_values()` path for
  brightness and display transform. The visual grid intentionally excludes
  the snake transport-order permutation, because it represents physical LED
  coordinates rather than flattened HID index order.
- Multi-frame selection follows the established library preview policy and
  uses frame 2; static files use frame 1. The panel clearly labels this as
  `SELECTED PREVIEW`, `NOT PLAYING`, and `HID INACTIVE`.
- The panel exposes the selected name and frame count/status. No connection
  state, successful transmission, or active playback is fabricated.
- Native-looking disabled Qt sliders were replaced by lightweight Studio
  value bars sourced from the real config values for brightness and speed.
  Orientation text continues to come from the existing transform mapping.
- The compact bottom bar can show the current selected preview name while
  keeping the HID-inactive state explicit.

## Threading / stale-work protection

- `PreviewDecodeWorker` performs the selected-frame decode off the GUI thread.
- Each selection increments a generation number. Older workers are asked to
  stop and their results are ignored when they no longer match the current
  generation, preventing rapid clicks from applying stale previews.
- Application shutdown interrupts and joins preview workers before Qt exits.

## Verification

- Unit tests validate 64 colors, brightness scaling, existing rotate180
  semantics and second-frame GIF selection.
- QML smoke exercises the real StudioState/QML stack and verifies at least
  the desktop/drawer preview components expose
  a 64-pixel matrix contract, alongside all previous responsive/menu checks.
- RCU-OPSL final check: **132/132 unittest PASS**, QML smoke PASS and
  existing pixel-render regression PASS.

## Still UI-04, not implemented here

- HID connection/reconnect and true Connected/Disconnected state.
- Actual playback frame stream synchronized with the existing playback clock.
- Live Now Playing, Stop and interactive brightness/speed/orientation writes.
- Transmission acknowledgement/error semantics.

Production `VERSION` remains 1.2.1. Tkinter, HID backend, updater, installer,
user media and persisted configuration semantics are unchanged.
