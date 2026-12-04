# Help & Support — development preview

The support UI is on the develop branch only. No official release has been published. The existing HID, playback and configuration paths are unchanged. The SDK file is vendored from USM commit 0662419a7d9d3f612dd652eeabc70dd394227880; keep protocol compatibility.

## Provision the public key before testing

From the repository root, copy only the public key via trusted SSH:

    scp root@unraid.lan:/mnt/user/appdata/UnifiedSupportManager/data/keys/public.pem support_public.pem

Verify its SHA-256 against the source using `Get-FileHash .\support_public.pem -Algorithm SHA256` and `ssh root@unraid.lan "sha256sum /mnt/user/appdata/UnifiedSupportManager/data/keys/public.pem"`. The public key is safe to commit after verification. Never copy or commit private.pem, passwords or env files. The app does not download keys or allow changing the key in the UI. The build refuses to package without a valid RSA-3072 public key. An already installed executable is not changed by this test.

## Run

    py -m pip install -r requirements.txt
    py -m unittest discover -s tests -v
    py seiren_emote_gui.py

Click Help & Support > Report a bug. Enter synthetic text, optionally enable the two diagnostic checkboxes, review exact JSON, explicitly consent, save an encrypted .usm.json and open the browser upload page. Select the same file if retrying. Complete Turnstile and check the matching reference in USM Admin. The app never sends data itself. The user manually uploads through the existing public USM page. No login is required. The optional application snapshot is appended to the description to keep the deployed v1 schema compatible; no raw logs, file names, environment variables, full config or hardware probing. User-entered text is not automatically scrubbed.

The development report version is 1.1.0+support-dev. Update this before an official release. To build a local standalone executable after provisioning the key, run `.\build_windows.ps1 -SkipInstaller`. Installer and release validation remain separate. Do not merge to main before approval: the main-branch CI can publish a release.
