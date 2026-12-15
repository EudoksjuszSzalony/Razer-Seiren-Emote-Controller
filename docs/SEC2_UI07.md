# UI-07 — release candidate (1.2.1-10)

The development branch still has production VERSION=1.2.1; no release is
published. The existing Windows installer workflow invokes build_windows.ps1.
For VERSION >= 2.0.0 that entrypoint delegates to the stable Studio builder
without changing the production artifact filename, installer AppId, signed
manifest format, or approval-controlled signing workflow. For 1.x it continues
to build the classic interface.

The stable marker is packaged only for explicit stable builds on a 2.x version.
Stable builds omit preview branding and may install verified updates only
when installed with the helper. Preview remains a separate installer and
cannot become stable just by adding the marker to a 1.x package. Separate
package stamps protect against mixing stable and preview trees.

## Release checklist
- [ ] Confirm installed preview on Dominator: playback, reconnect, tray,
  autostart, settings, import, orientation, brightness, USM report editor.
- [ ] Perform physical DPI and frame timing checks and document results.
- [x] On a disposable Windows profile, install the classic 1.2.1 baseline,
  seed configuration and emotes, then upgrade using a local-only stable
  2.0.0 candidate; compare data and verify uninstall/reinstall.
- [x] Verify signed update from baseline using lab-only keys and a matching
  baseline public key. Tampered installer/signature must fail; no production
  signing secrets are used in lab.
- [ ] Complete Qt license and redistribution review.
- [ ] Explicitly approve final VERSION=2.0.0, release notes and main merge.
- [ ] Validate CI artifact digest, then approve production-release signing
  environment and publish through existing workflow.

Do not merge to main or publish a tag before approval. Preview 1.2.1-10:
` .\build_studio.ps1 -PythonExe .\.venv-ui2\Scripts\python.exe `.

## RCU-OPSL verification
- Preview 1.2.1-10: 140/140 unit tests, frozen smoke at all four DPI
  factors, installer compile (exit 0), actual silent installation, installed
  smoke and uninstall (exit 0).
- Local-only 2.0.0: built through the production entrypoint with 140/140 tests,
  frozen DPI smoke and installer compile (exit 0); not signed or uploaded.
- Local classic 1.2.1 baseline built through the same production entrypoint.
  Actual silent 1.2.1 installation with autostart, in-place upgrade to local
  2.0.0, installed QML smoke, unchanged SHA-256 of synthetic config and GIF
  in isolated LOCALAPPDATA, unchanged startup command, then successful
  uninstall and startup cleanup (exit 0).
- This is a direct installer upgrade test using a clean test machine and
  synthetic data, not the signed network updater and not a real user library.
  It does not close the signed-update, hardware, performance or license gates.

## Signed update lab — 2026-12-07
RCU-OPSL, local classic 1.2.1 and stable 2.0.0 installers. The helper was
frozen from the existing updater source with baseline VERSION and an
ephemeral Ed25519 public key. The private key remained in memory; neither
production secrets nor published assets were used.

- Modified signature: rejected, baseline remained 1.2.1.
- Modified installer (same length, last byte flipped): rejected, baseline
  remained 1.2.1.
- Original signed installer: helper exit 0, installed VERSION=2.0.0,
  production public key restored by installer, staged files removed.
- Uninstall succeeded; no SEC process or startup entry remained.
- Total lab runtime: 53.95 s (including helper build).
- This exercised a frozen helper with local staged assets, not GitHub
  transport or the automatic restart option. The earlier direct migration
  test separately verified settings/emote hashes and startup preservation.

## Redistribution review (open)
SEC is GPLv3. Candidate contains Qt 6 Core, Gui, Network, OpenGL, Qml,
Quick, Quick Controls, Quick Effects, Quick Layouts, StateMachine, Svg and
Widgets DLL families. Installed development wheels report PySide6 and
shiboken6 6.12.1. The complete packaged notices, matching corresponding
sources and redistribution instructions must still be verified before
publication. See https://www.qt.io/development/open-source-lgpl-obligations
and https://doc.qt.io/qt-6/licensing.html. No compliance conclusion is
claimed from the DLL inventory alone.

## Preview 1.2.1-11 — RCU-OPSL
Build commit 64b4130, Python 3.13.15 x64, Qt/PySide6 6.12.1.
- 141/141 unit tests passed; frozen smoke passed at 100/125/150/200%.
- Inno installer compiled; 57,696,224 bytes.
- SHA-256 E929629BA9AB6410AD8D4A373E573A78675AFEF161E3E4B6D060BDA2B547C5C2.
- Actual clean install, all 138 installed binary hashes match inventory,
  installed smoke passed and uninstall returned zero.
- Notice bundle covers 29 build environment distributions and 138 packaged
  binaries. Full matching corresponding source and component notice review
  remain publication gates.
- Synthetic benchmark (158 generated static GIFs, one run per DPI; timings
  in ms, startup excludes fixture generation and freezer bootstrap):

| DPI | QML startup | Resize p95 | Resize max | Process total |
|---|---:|---:|---:|---:|
| 100% | 353.21 | 79.74 | 83.61 | 3182 |
| 125% | 330.40 | 79.65 | 83.80 | 3123 |
| 150% | 334.56 | 91.34 | 94.07 | 2866 |
| 200% | 356.76 | 90.43 | 93.39 | 2267 |

These are QML event-processing timings, not GPU frame intervals, and
cannot be treated as FPS or physical HID latency. Real V1/V2 comparison,
CPU/RAM/GPU measurements and connected microphone timing remain open.
Run tools/Measure-Studio.ps1 on Dominator for a comparable three-run
synthetic baseline. No production release was made.

## Dominator — 1.2.1-11 synthetic benchmark (user-reported)
Installer compiled successfully, Inno compile 24.453 s. Three runs per DPI.
Median results in ms:

| DPI | QML startup | Resize p95 | Resize max | Process total |
|---|---:|---:|---:|---:|
| 100% | 540.91 | 21.06 | 23.04 | 1823 |
| 125% | 554.10 | 20.20 | 22.12 | 1826 |
| 150% | 545.34 | 21.95 | 24.33 | 1807 |
| 200% | 540.75 | 18.00 | 23.44 | 1808 |

Synthetic event processing is substantially faster on Dominator than VM;
it is not a GPU frame timing or V1 versus V2 comparison.
See SEC2_RELEASE_AUDIT.md and RELEASE_2.0.0_GATE.json for publication gates.
