# Seiren Emote Controller v2.0.0 — Studio

A major redesign of the desktop controller for the Razer Seiren Emote.
The native 8×8 HID playback backend remains the core of SEC.

## What's new

- New dark, responsive Qt Quick Studio interface with desktop sidebar and compact navigation.
- Redesigned emote library: search, static/animated classification by actual frame count, sorting, density choices and crisp pixel-art thumbnails.
- Live microphone matrix preview with brightness, playback speed, rotation, mirror and start/stop controls; collapse the device panel into a compact bottom bar.
- Preview brightness is perceptually adjusted for readability; it does not alter the brightness sent to the microphone.
- Playback runs independently of the UI and local thumbnail metadata is processed asynchronously.
- Settings and Help & Support pages, including the Unified Support Manager report editor. Reports are reviewed before submission.
- Windows tray controls, full-brightness animated tray icon, remembered preferences and autostart integration.
- Signed update verification remains compatible with the existing stable updater.

## Updating from 1.x

Install the new version over your existing installation or accept the built-in update when it is offered.
Local settings and emotes remain in `%LOCALAPPDATA%\SeirenEmoteController`.
A local migration test from 1.2.1 verified preservation of synthetic settings and GIF data. Clean Windows installation and upgrading from the previous stable release were also confirmed by the project owner using the r7 release candidate.
Back up your own library before major upgrades if desired.

Windows 10/11 x64. No separate Python or OpenRGB installation required.
Microsoft Visual C++ Redistributable x64 14.52.37025 or later is required and must be obtained separately from [Microsoft](https://aka.ms/vc14/vc_redist.x64.exe). Setup checks this prerequisite and exits without installing SEC if it is missing or outdated.
The installer is not Authenticode-signed; Windows SmartScreen may display a warning.
The SEC updater verifies an Ed25519-signed manifest and installer SHA-256 before execution.

Streaming integrations and a layer-based emote editor are not included in this release.
SEC does not redistribute proprietary Razer emote artwork.

## Open source

SEC is GPL-3.0. Third-party notices and the distribution inventory are included in the installed `Licenses` directory. Source and third-party redistribution information accompany the release.
