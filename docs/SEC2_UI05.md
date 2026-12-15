# UI-05 — Studio preview 1.2.1-6

- Settings: compatible clear-on-exit, animated tray, startup/daily update checks and explicit Windows Run registration. The preview uses the original SEC registration rather than adding another startup entry. Enabling it requires confirmation; the classic entry is not changed on launch.
- Qt system tray: show/hide, playback toggle, exit; close hides only when a tray is available; `--tray` startup, fallback to visible window.
- Shared CrashJournal and bounded SessionTelemetry; preview refuses to start HID if the existing diagnostic lock cannot be acquired. Do not run the classic GUI alongside Studio.
- USM opens the existing independent support editor using validated stdin IPC; no automatic upload, unchanged encryption/consent. Previous-session diagnostics may be discarded only after confirmation.
- Update checks use the existing version checker, startup/daily scheduling and manual action. Development preview cannot install production updates; verified installation remains in the unchanged production updater until UI-06 packaging.
- Configuration preserves unknown fields when saving; playback process counters are sampled without per-frame event queues.
- Windows hardware and real system-tray/registry interaction, support delivery and signed installer migration remain acceptance tests on Dominator / UI-06. No production release is made by this change.
