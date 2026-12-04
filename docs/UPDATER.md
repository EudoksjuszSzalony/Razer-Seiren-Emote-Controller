# SEC updater (development)

A background startup check queries the public GitHub latest stable release. Help & Support provides Check for updates, a startup-check toggle (default on), and Download and install updates on exit (default off). With the latter enabled a verified update is staged in a random TEMP directory; it installs after a normal SEC exit, never when hiding to tray. Manual checks offer download and installation explicitly. Source runs only check for releases. No updater activity sends diagnostic data, and no USM changes are needed.

Only a newer exact major.minor.patch version is eligible. The fixed GitHub repo must provide a versioned EXE, sec-update.json and raw 64-byte sec-update.sig. The pinned Ed25519 public key verifies the manifest, which binds project, platform, version, name, size and SHA-256. HTTPS uses native truststore, redirects are host restricted, maximum installer size is 300 MiB. The helper is copied outside the install directory and re-verifies signature/hash after the parent process exits. Inno AppMutex prevents installing while another SEC process holds the named mutex; no force-close or automatic reboot. The installer remains visible in silent-progress mode. An explicit Install now action restarts SEC after verifying the newly installed VERSION; automatic install on exit restarts only when the separate Restart after automatic update setting is enabled (default off). The helper preserves the visible/tray mode. Failed installs never trigger automatic restart. No auto retry; normal successful installation removes the EXE and manifests from staging, but the helper file and failed/interrupted staging may remain in TEMP. Not a defense against local malware running as the same user. No automatic application rollback is implemented.

## Provision keys once (trusted Windows PC)

Install dependencies. Generate a dedicated encrypted Ed25519 private key outside this repo and retain an offline backup. Use a strong passphrase. The public key is independent from USM RSA.

    py tools/sign_update.py keygen C:\path\outside-repo\sec_update_private.pem update_public.pem

Verify the public key fingerprint and commit only update_public.pem, plus the previously verified support_public.pem if not tracked. Never commit the private key or passphrase. Windows packaging intentionally fails without both public keys. VERSION is the shared source for UI, reports, packaging and signing; increment before the first release with updater. Do not reuse a version tag.

## Build and publish

Build locally using build_windows.ps1 or use the GitHub workflow. Future main pushes create a draft only; existing releases are never replaced. Download the exact versioned installer from the draft, run the following from the matching source checkout (VERSION must match the EXE), and retain the original EXE unchanged.

    py tools/sign_update.py sign C:\path\outside-repo\sec_update_private.pem release\SeirenEmoteController_Setup_VERSION.exe

Upload sec-update.json and sec-update.sig to the draft alongside the exact signed EXE. Verify files and publish manually as latest stable. The initial updater-capable version must be installed manually; old SEC has no updater. The Ed25519 signature authenticates SEC's updater, not Windows Authenticode/SmartScreen. Future key rotation needs a separately planned trust transition.

Before release: offline test suite; build onefile helper and onedir app; test on a disposable Windows VM with two increasing signed versions and separate test installation/profile; confirm config/emotes, autostart, normal exit, multiple instances, no Windows restart and optional SEC restart, tampered/missing signature and interrupted download. Do not publish a fake test release to the public repository.
