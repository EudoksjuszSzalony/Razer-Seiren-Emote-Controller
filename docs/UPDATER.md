# SEC updater

A background check queries the public GitHub latest stable release on startup and every 24 hours while running. A lightweight one-minute Tk timer compares a wall-clock deadline, so an overdue check runs after waking from sleep. The tray and Help & Support both offer Check for updates; Help & Support also offers the startup/daily check toggle (default on). When a newer version is available, a confirmation dialog appears even if the application is hidden in the tray. Accepting downloads and verifies the update, then exits SEC normally and restarts it after installation. Declining does not install or download anything; the next automatic check is due in 24 hours, or check manually at any time. Source runs only check for releases. No updater activity sends diagnostic data.

Only a newer exact major.minor.patch version is eligible. The fixed GitHub repo must provide a versioned EXE, sec-update.json and raw 64-byte sec-update.sig. The pinned Ed25519 public key verifies the manifest, which binds project, platform, version, name, size and SHA-256. HTTPS uses native truststore, redirects are host restricted, maximum installer size is 300 MiB. The helper is copied outside the install directory and re-verifies signature/hash after the parent process exits. Inno AppMutex prevents installing while another SEC process holds the named mutex; no force-close or automatic reboot. The installer remains visible in silent-progress mode. An accepted update restarts SEC after verifying the newly installed VERSION. Ordinary application exits do not install updates. The helper preserves the visible/tray mode. Failed installs never trigger automatic restart. No auto retry; normal successful installation removes the EXE and manifests from staging, but the helper file and failed/interrupted staging may remain in TEMP. Not a defense against local malware running as the same user. No automatic application rollback is implemented or required for this feature; use the previous installer manually if necessary. A failed check/download does not modify the installed application.

## Provision keys once (trusted Windows PC)

Install dependencies. Generate a dedicated encrypted Ed25519 private key outside this repo and retain an offline backup. Use a strong passphrase. The public key is independent from USM RSA.

    py tools/sign_update.py keygen C:\path\outside-repo\sec_update_private.pem update_public.pem

Verify the public key fingerprint and commit only update_public.pem, plus the previously verified support_public.pem if not tracked. Never commit the private key or passphrase. Windows packaging intentionally fails without both public keys. VERSION is the shared source for UI, reports, packaging and signing; increment before the first release with updater. Do not reuse a version tag.

## Build and publish

Build locally using build_windows.ps1 or use the GitHub workflow. Future main pushes create a draft only; existing releases are never replaced. Download the exact versioned installer from the draft, run the following from the matching source checkout (VERSION must match the EXE), and retain the original EXE unchanged.

    py tools/sign_update.py sign C:\path\outside-repo\sec_update_private.pem release\SeirenEmoteController_Setup_VERSION.exe

Upload sec-update.json and sec-update.sig to the draft alongside the exact signed EXE. Verify files and publish manually as latest stable. The initial updater-capable version must be installed manually; old SEC has no updater. The Ed25519 signature authenticates SEC's updater, not Windows Authenticode/SmartScreen. Future key rotation needs a separately planned trust transition.

Release checklist: commit the verified public keys only, build and run the offline suite, sign the exact draft installer, upload both signature assets, and publish manually. Local 1.1.0 → 1.1.1 helper installation and restart passed on Windows. The real GitHub download of a signed newer public release is only verifiable once one exists; the first updater-capable release is installed manually. No fake test releases. See the local lab below for optional reproducibility.

## Local update lab

Use the preserved unpublished 1.1.0 development installer only on a disposable VM snapshot. Build a local 1.1.1 candidate using tools/Build-UpdateLab.ps1 with the same signing key pinned in the baseline. This creates a detached worktree outside the repository and changes VERSION there only. Never publish or distribute this signed test candidate; it is trusted by clients with the same key. Copy only the baseline installer and candidate bundle to the VM, never the private key. Use Invoke-UpdateLab.ps1 -DisposableVM -Tamper first, then restart baseline normally and run without -Tamper. Exit SEC normally within 60 seconds when requested. This exercises the real helper and installer, not GitHub discovery/download/UI. Verify config, emotes and reports manually. The negative test confirms failure and unchanged version, but cannot prove rejection cause from the generic helper error alone. Restore VM snapshot to repeat. Staging is retained for troubleshooting. No automatic rollback is planned.

Build supports -InstallerOnly (requires stamp from a full build, verifies exact packaged tree and source VERSION/public keys; does not compile changed Python code), -Clean (explicit PyInstaller clean build), and -InnoSetupPath. Inno discovery includes current-user installs and PATH.
