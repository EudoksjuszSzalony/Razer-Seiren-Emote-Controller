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
- [ ] On a disposable Windows profile, install the classic 1.2.1 baseline,
  seed configuration and emotes, then upgrade using a local-only stable
  2.0.0 candidate; compare data and verify uninstall/reinstall.
- [ ] Verify signed update from baseline using lab-only keys and a matching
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
