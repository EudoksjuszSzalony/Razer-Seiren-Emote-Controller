# Seiren Emote Controller v1.2.0

This release adds built-in support and software updates while keeping the existing Seiren Emote playback workflow.

## What's new
- **Help & Support:** report a bug directly from SEC, with a description, optional contact email and a preview of included diagnostics. Community questions and suggestions are available through GitHub Discussions.
- **Private diagnostics:** encrypted reports include system information, connection state, recent events and errors, and playback counters. No raw exception messages, media files or device serial numbers are collected by the diagnostic recorder.
- **Previous-session recovery:** a small local diagnostic checkpoint can help investigate an unclean exit. It is not uploaded automatically and can be discarded before sending a report.
- **Software updates:** SEC checks for stable releases on startup. Check manually from Help & Support or the system tray; optionally download and install verified updates on normal exit, with an optional restart.
- **Windows installer:** bundles the update helper and verification keys. Updates are verified against a signed manifest and SHA-256 before execution.

## Installation
Download `SeirenEmoteController_Setup_1.2.0.exe` (or the Latest alias) and install it. Exit any running SEC instance first. Existing media and configuration are stored separately from program files. Windows 10/11 x64; no separate Python installation required.

This is the first public version containing the updater, so users of earlier public releases must install it manually. Startup checks are on by default; automatic installation is opt-in. The update signature is independent of Windows Authenticode, so SmartScreen may still show a warning.

If you encounter a problem, use **Help & Support → Report a bug**.
