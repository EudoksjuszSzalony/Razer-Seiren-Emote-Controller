# Help & Support — development preview

The support UI is on develop only. No official release has been published. The existing HID, playback and configuration paths are unchanged. The SDK is based on USM commit 0662419a7d9d3f612dd652eeabc70dd394227880 and extends its v1 archive with two allowlisted diagnostic files.

## Provision the public key before testing

From the repository root, copy only the public key via trusted SSH:

    scp root@unraid.lan:/mnt/user/appdata/UnifiedSupportManager/data/keys/public.pem support_public.pem

Verify SHA-256 against the source with `Get-FileHash .\support_public.pem -Algorithm SHA256` and `ssh root@unraid.lan "sha256sum /mnt/user/appdata/UnifiedSupportManager/data/keys/public.pem"`. The public key is safe to commit after verification. Never copy or commit private.pem, passwords or env files. The app does not download keys or allow changing the key in the UI. The build refuses to package without a valid RSA-3072 public key.

## Run

    py -m pip install -r requirements.txt
    py -m unittest discover -s tests -v
    py seiren_emote_gui.py

Deploy USM commit 082940ac237cf8aad83ac14e97e83fe1cb593358 or newer (both Worker and Docker) before testing. Windows Edge WebView2 Runtime is required; actual Windows/Turnstile compatibility must be verified.

Help & Support is now a menu. Report a bug opens one SEC-owned WebView2 window in a helper process that never starts HID/tray. Required system.json and application.json are checked and previewable inline; report text and diagnostics stay local. Clicking Send is explicit consent. The client writes only the encrypted envelope in a random OS temporary directory, changes the same window to the hosted Turnstile challenge, verifies the page URL and then posts the encrypted payload over HTTPS from Python. No browser launch or file selector. Retries in the same window use the original UUID; the temporary directory is cleaned on normal exit (forced termination may leave encrypted files). Closing after a send has started cannot guarantee cancellation. No automatic uploads. Public community/docs links still open the browser.

The archive contains report.json, system.json and application.json; the last two contain only allowlisted system metadata and a passive backend/connection/playback snapshot. No raw logs, file names, environment variables, full configuration or additional HID operations. User-entered text is not automatically scrubbed. Test with synthetic data; check the same reference in USM Admin and the two separate diagnostic panels. Verify cancellation, failed challenge, retry and no duplicate on an uncertain delivery before release.

The development report version is 1.1.0+support-dev. Update this before official release. To build a local standalone executable after provisioning the key, run `.\build_windows.ps1 -SkipInstaller`. Installer and release validation remain separate. Do not merge to main before approval: main-branch CI can publish a release.

## Transport troubleshooting

The single-window error shows the failing stage, exception class and numeric OS/TLS codes only. No raw exception messages, response bodies, report data or tokens are displayed. From the repo root, `py -c "import seiren_support as s; print(s.health_probe())"` checks the same HTTPS stack without sending a report. A successful health probe does not establish that a POST succeeded. Check the original report UUID in the local admin inbox before creating another report after an uncertain result. TLS verification remains enabled; do not disable it to diagnose certificate errors.

USM HTTPS uses a dedicated truststore.SSLContext with CERT_REQUIRED and hostname verification. On Windows truststore uses native CryptoAPI certificate-chain validation. Both health and submit use the same opener. No global SSL injection, no unverified fallback, no bundled replacement CA, and no redirect following. This addresses the observed difference between working Windows Schannel/.NET and Python OpenSSL verify_code=10 on the development PC; verify the new health probe on Windows before reporting success. The PyInstaller build explicitly collects truststore submodules. No changes to the report encryption or Turnstile protocol.

## Structured session telemetry

New support reports include required inline previews of events.json, errors.json and playback.json, in addition to the base files. The main process keeps at most 100 events and 50 errors independently in RAM, with dropped counts, relative uptime and five passive playback counters. No raw error messages, filenames, USB paths, serials, frame contents or config values are collected. Tk callback errors are recorded as fixed codes/classes; no crash dumps or persistence after exit yet. No additional device queries. The snapshot is captured when the report opens and passed via a bounded inherited stdin pipe (no diagnostic payload in command-line arguments or a plaintext temp file). The frozen Windows path reads the redirected STD_INPUT_HANDLE; verify this with the packaged executable. Existing encrypted TEMP, Turnstile, HTTPS and native truststore remain. Deploy the compatible USM validator at e7b46a0d71b2e587fde8185a790770e70431a478 or later first.

## Previous-session recovery

SEC writes only sanitized error history and playback counters to its local Diagnostics directory, atomically every 15 seconds. The journal is plaintext but contains no user-entered report, raw traceback, paths, credentials or media. One process owns the journal; a second instance does not overwrite it. Normal exit removes the active checkpoint. On next start after an unclean exit the previous checkpoint is retained until discarded or replaced by a newer unclean session. A power loss or forced termination also counts as unclean, and the last 15 seconds may be absent. Uncaught exceptions escaping the mainloop receive an allowlisted exception class. No automatic upload, crash dump, or raw stack collection. The next report previews optional-in-presence crash.json alongside the current files; discard it via Help & Support before reporting if unwanted. Deploy USM a49645c9f90f0c3781a3f5cdb99b7c46d4f6e8ab or newer first.
