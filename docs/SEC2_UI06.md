# UI-06 — Studio 1.2.1-8

The production VERSION and 1.x release workflow remain unchanged.

- Expanded navigation has a 12 DIP icon inset, separate from the 3 DIP selection stripe. Compact navigation retains centered icons.
- Build a separate Windows preview using ` .\build_studio.ps1 -PythonExe .\.venv-ui2\Scripts\python.exe ` (Inno Setup 6 required). Use `-SkipInstaller` for the onedir executable, or `-InstallerOnly` after a verified full build.
- The preview installer uses its own AppId, install directory and filename. Both editions intentionally share the existing SEC configuration and Emotes directory; exit the running SEC before switching editions. No automatic startup registration by the preview installer; the tray/settings toggle remains available.
- Frozen build includes QML/assets, Qt Quick/Controls/SVG, signed-update public key and isolated helper. Packaged smoke runs at 100%, 125%, 150% and 200% Qt scaling. The source preview never installs production updates; a future explicit `-Stable` build requires VERSION >= 2.0.0 and an installed package. Stable uses the existing production AppId and signed update flow.
- Existing unknown configuration keys are kept on save. Migration regression tests verify repeated round trips; no new data directory or conversion of emote files.

## Gates before UI-07
- Verify installer install/uninstall and upgrade from 1.2.1 using a disposable Windows profile; compare configuration and emote hashes, registry startup, signed update helper and rollback behavior.
- Measure real library and 1000+ synthetic items, frame times, GPU/CPU/RAM, HID timing, cold/warm startup and monitor DPI switching on Dominator. Qt scale factor smoke is not physical multi-monitor DPI testing.
- Audit Qt module license notices and source/relinking obligations before public distribution; review bundled DLLs and installer size. Preview is for development testing, not a public release.
- Run signed update end-to-end with staging keys in the existing update lab; do not use production signing keys for preview.

## Preview 1.2.1-9 — reduced distribution
The Studio build uses PySide6 Essentials and a Studio-only QML hook that collects
QtQuick, Basic controls, layouts and their runtime dependencies. Optional
WebEngine, PDF, virtual keyboard and 3D modules are not required by the SEC UI.
USM continues to use the system Edge WebView2 backend (not Qt WebEngine).
The build rejects unexpected large Qt modules, runs the existing four DPI smoke
tests and retains the signed-update helper. Legacy production packaging is
unchanged. When adding new QML imports, review the allowlist and rerun the
frozen smoke tests.
