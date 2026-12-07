# SEC 2.0.0 — redistribution audit and release preparation

Status: **BLOCKED for public redistribution; release candidate preparation only.**
Scope: 1.2.1-11 Windows x64 frozen package, RCU-OPSL, Python 3.13.15,
PySide6 6.12.1, 138 DLL/PYD/EXE files and 29 build distributions.
The final CI package must be audited again if dependencies differ (CI
now selects Python 3.13.15 for VERSION=2.0.0 and constrains audited dependencies).

## Inventory findings

| Component | Observed version / evidence | Review disposition |
|---|---|---|
| SEC | GPL-3.0, repository LICENSE | Source and build scripts present; version tag must identify the shipped build |
| Qt/PySide6/shiboken6 | 6.12.1; QtCore, Gui, Network, OpenGL, Qml, Quick, Controls, Effects, Layouts, StateMachine, Svg, Widgets; image/platform/TLS plugins | GPL/LGPL terms; matching module source and third-party notices needed |
| Qt OpenGL fallback | opengl32sw.dll | Qt documents Mesa llvmpipe; exact build provenance, notices and source not verified |
| CPython/Tcl/Tk | 3.13.15, python313.dll, tcl86t.dll, tk86t.dll | Runtime license available; collector now includes CPython and available Tcl/Tk notices; embedded dependency coverage still review |
| Pillow | 12.3.0, MIT-CMU, seven compiled extensions | Wheel notice present; codec dependency notices/source provenance need review |
| cryptography | 47.0.0, Apache-2.0 OR BSD-3-Clause | Wheel notice present; embedded OpenSSL and Rust code plus separately shipped OpenSSL DLLs need review |
| hidapi | 0.15.0, four wheel notice files, compiled HID binding | Verify selected license and bundled native library |
| pystray / openrgb-python | 0.19.5 LGPLv3 / 0.3.8 GPLv3 | Preserve license and exact corresponding source for distributed modules |
| pywebview / pythonnet / clr_loader | 5.4 / 3.2.1 / 0.3.1 | WebView2 managed/native DLLs and browser interop shipped; verify Microsoft redistribution terms and embedded components |
| proxy_tools | 0.1.0 MIT classifier, zero wheel notice files | Frozen archive confirms shipped; installed source equals PyPI sdist and upstream commit db43f1e; source header says BSD, upstream BSD notice now included |
| cffi / six / truststore / packaging / typing_extensions | 2.1.1 / 1.17.0 / 0.10.5 / 26.4 / 4.16.0 | Wheel notices available; confirm frozen module inventory |
| PyInstaller | 6.22.3 | Bootloader and frozen helper included; verify exception and notices |
| Microsoft VC runtime | MSVCP140, VCRUNTIME140 DLL families | Verify exact redistribution provenance and terms |
| Icons | SVGs in repository, no external attribution in files | Confirm provenance against Lucide/Feather; do not assume copied or licensed |
| Razer artwork | not intentionally bundled | Verify final artifact contains no proprietary GIFs |

Qt WebEngine, Pdf, Quick3D and VirtualKeyboard were absent from the tested
binary inventory; installed build wheels are not proof of redistribution.
Qt's commercial wheel notice is not a grant of a commercial license.
No conclusion of legal compliance is made based on package classifiers.

## Corresponding source

Upstream Qt module archives (qtbase, qtdeclarative, qtsvg, qtimageformats,
qtscxml) and PySide setup archive are available at exact 6.12.1 URLs.
Source collection uses upstream SHA-256 sidecars. Matching archive names
alone do not establish that the source corresponds to the wheel build;
verify build patches/configuration and third-party notices. Mesa, CPython,
native Python-wheel embedded dependencies and redistributables remain open.
Upstream links alone do not complete the distribution obligation.

Official references:
- https://www.qt.io/development/open-source-lgpl-obligations
- https://doc.qt.io/qt-6/licensing.html
- https://doc.qt.io/qt-6/licenses-used-in-qt.html
- https://doc.qt.io/qt-6.12/windows-graphics.html
- https://docs.python.org/3.13/license.html

## Release procedure

1. Complete component provenance and notice coverage, acquire and verify
   matching corresponding sources and build/replacement instructions.
2. Create reviewed source bundle `SeirenEmoteController_Source_2.0.0.zip`.
   Record its exact SHA-256 (prefix `sha256:`) in
   `docs/RELEASE_2.0.0_GATE.json`, mark review fields only after verification.
   The source archive must include sufficient build material for the exact
   installer; do not use a placeholder ZIP.
3. On explicit release approval set VERSION=2.0.0, merge to main and let
   Windows installer CI create the stable draft. Verify CI environment
   and artifact inventory against the audit. Upload the exact reviewed
   source bundle to the draft.
4. Dispatch Sign & Publish Release from main; the release script rejects
   missing/mismatched source asset and incomplete gate before signing.
   Confirm production-release environment approval only after validating
   installer digest, source digest and release notes.
5. After publication verify release metadata and signed update assets.
   Do not substitute the unsigned local lab installer for the CI artifact.

No tag, production key use or public release during this preparation.

## Source collection evidence (RCU-OPSL)

Six Qt/PySide 6.12.1 archives were downloaded and matched their official
SHA-256 sidecars; retained with JSON inventory at
`C:\Users\CyberCAD\Documents\SEC2-SourceAudit-6.12.1`.

| Archive | SHA-256 |
|---|---|
| qtbase | cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53 |
| qtdeclarative | 91853e52d7ba958bfd85ea46b5efcf4a3b28b02e7bcd0e7c97a7b797ed6d1ecc |
| qtsvg | 6a7157a9a0556a129ae6582c7fbe57a0d6c0b83083cfcbd38d5d4a93b30c46e1 |
| qtimageformats | 20a40732228cf0734c5b2335d4a816c1cab97dcdcc6d13073c0b1065e1c6c608 |
| qtscxml | d86c009901920732e7e579b2bf50e6d6b9e9b64c6f70b75e494eb68b98fd95d5 |
| pyside-setup | 0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300 |

19 of 21 Python package source distributions downloaded and matched
PyPI's published SHA-256. The two packages without matching PyPI sdists
were retrieved from exact upstream tags: openrgb-python v0.3.8 commit
7b23654ff7e0fb2e705ea5262fcc24ae2b8bf7fd and pystray v0.19.5 commit
1907f8681d6d421517c63d94f425f9cdd74d0034. Their source archives and
PyPI source inventory are retained in the same directory. Correspondence
with the actual wheels and embedded libraries remains to be verified.

Release-preparation tests: 143/143 on RCU-OPSL. Six release-publishing tests
also passed with VERSION=2.0.0 in an isolated worktree. The production
VERSION on develop remains 1.2.1 until approval.

CPython 3.13.15 source archive downloaded from python.org; verified SHA-256
1e66a7945a48390ee4c2a4268a0e4185884059a13c4aab6d148aa208deea4a76
matches the official release page. Production candidate dependencies are
constrained to the inspected versions, but clean CI still requires a binary
inventory comparison. The pinned runtime is not a claim of current security
patch status; changes to it require re-audit.

### Follow-up verification, 2026-12-07

RCU-OPSL completed the isolated stable 2.0.0 build from the release-preparation
checkout (develop 52fd885a08e1fd50b7b5527ac86c0ef378155251 with local VERSION=2.0.0).
Inno Setup compilation: 42.610 s; installer 57,700,233 bytes; SHA-256:
`70a92e64c4732b526fee9c2027810e799ad5be0b275964003ea4734ec9f4c69a`.
The packaged inventory lists 138 binaries. This is a lab candidate, not a
published or signed CI artifact.

All eight CPython external source archives selected by PCbuild/get_externals.bat
were obtained from exact python/cpython-source-deps commits; inventory JSON
with URLs, commits and hashes is retained under cpython-external-sources.

| Archive | SHA-256 |
|---|---|
| bzip2-1.0.8 | ab14accac86cdd92021d50465deeb221b476d6675bd1383d3c7fb83751c2e0a3 |
| libffi-3.4.4 | a9b2840c1b99a2b57746c50f1f2ab902420628111690ec420e7293ec1f502d7b |
| openssl-3.0.21 | c07dd62603b59d1ab8678843753024905ec5bcefc8fb231b153c852bfd7a480c |
| sqlite-3.50.4.0 | e8d069c4d94cca67809f2d38c299ecc596f93b00061db197c0562cdd042a3418 |
| tcl-core-8.6.15.0 | 2b75b091c495481b83b6e00c5911a4b4ed56dac9bc19e6cab93e098e284d282e |
| tk-8.6.15.0 | 048a39ee5e3d4ff95e1fce245297123748b5b21e1784ad93a7a10ac4023dc5c7 |
| xz-5.2.5 | 115433c946ee069e857fd04cf41b38a4a74ed45d868a3b2e08ccd4a1f04f39d0 |
| zlib-1.3.1 | 1fe30e919eb560f495de9ee4bd7ba5216ce13f454affb4ccc32e15efa3878f5e |

The actual Mesa fallback DLL contains the string Mesa 11.2.2 and hashes to
f1bc949f81f758f4c22357cf157e30409caf104d3c6b7293c15bd27c79434b9b.
Qt documents this version as using LLVM 3.6; byte-for-byte comparison with
the published Qt binaries and exact source/build provenance remains pending.
See https://wiki.qt.io/MesaLlvmpipe and
https://download.qt.io/development_releases/prebuilt/llvmpipe/windows/.

Remaining release blockers: exact Qt wheel build configurations/patches and
third-party notices; Mesa/LLVM attribution and source; Pillow and cryptography
embedded native components; WebView2 SDK and VC runtime redistribution
terms; icon provenance and a reviewed source archive with replacement/build
instructions. The publication gate remains pending.

## Native component follow-up

- WebView2 SDK 1.0.2957.106: all five Microsoft SDK DLLs (Core, WinForms
  and x86/x64/ARM64 loaders) byte-match the exact official NuGet package.
  Its BSD-style LICENSE and third-party NOTICE are now shipped. The
  browser runtime itself is not redistributed.
- Pillow 12.3.0: queried the audited build interpreter, not system Python.
  Runtime reports FreeType 2.14.3, LittleCMS 2.19, WebP 1.6.0,
  AVIF 1.4.2, libjpeg-turbo 3.1.4.1, OpenJPEG 2.5.4, zlib-ng 2.3.3,
  TIFF 4.7.1; RAQM/libimagequant not reported enabled. The upstream
  wheel includes a bundled license document and CycloneDX SBOM. The
  latter also describes potential build variants, not proof of inclusion.
- Cryptography 47.0.0: reports OpenSSL 4.0.0, distinct from CPython's
  OpenSSL 3.0.21. Its wheel contains two SBOMs and separate Apache/BSD
  license texts; collector previously skipped those extensions and SBOMs,
  now corrected and regression-tested.
- Mesa 11.2.2 and LLVM 3.6.2 upstream archives downloaded as candidates,
  but the Qt-supplied signed SHA256 Mesa archive does NOT byte-match
  the distributed DLL (upstream b04de4541863bc7d8879040a78889c4849c1b1da2784c4630f734c146c2998ce).
  Exact wheel provenance remains outstanding.
- OpenSSL 4.0.0 candidate source downloaded. All candidate hashes are
  recorded in native-source-candidates/inventory.json on RCU-OPSL;
  these are locally calculated digests, not independent upstream verification.
- Qt and Python source archive notice extraction completed on RCU-OPSL
  under upstream-notices/inventory.json. These extracts are evidence,
  not a reviewed replacement for the complete installed notice set.
- Lucide and Feather upstream licenses retrieved and included conservatively.
  Original customized icon provenance remains to be checked.
- VC Runtime: owner reports no confirmed Visual Studio redistribution
  entitlement. Microsoft explicitly conditions redistribution on applicable
  Visual Studio terms. The current candidate includes app-local copies
  AND the separate one-file updater embeds VCRUNTIME140.dll and
  VCRUNTIME140_1.dll. Do not approve this candidate for redistribution.
  A possible alternative is a new build that excludes all such copies
  (including those inside the updater), requires Microsoft-installed
  runtime separately and validates installation/update on a clean
  Windows test machine. RCU-OPSL currently has no normal System32
  vcruntime140.dll or msvcp140.dll, so that smoke test would need the
  separately installed official prerequisite.
  https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
  https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

Gate remains pending: VC entitlement or verified alternative packaging,
exact Qt/Mesa source correspondence, native source/notice review and final
source bundle. No public release has been authorized or performed.

An audit-only build option, `build_studio.ps1 -Stable -SystemVCRuntime
-SkipInstaller`, filters the PyInstaller updater archive and removes app-local
VC runtime DLLs from the freshly generated onedir tree. It intentionally cannot
produce an installer or stamp reusable by InstallerOnly. It is not yet a
production solution: verify minimum system runtime and clean-machine smoke,
installer prerequisite handling and upgrade behaviour before enabling it.

### Follow-up tests

- RCU-OPSL, commit ee8829b14aea1f360fa2d039b501d62be0c85570,
  local VERSION=2.0.0: 146 unit tests passed.
- The system-runtime updater spec compiled successfully on Windows.
  CArchiveReader inspection confirmed that neither VC runtime library
  remains in the one-file helper. This verifies packaging, not execution
  on a clean machine with the prerequisite installed.
- All 32 registry crates in Cryptography 47.0.0 Cargo.lock were
  downloaded and matched their published lockfile checksums. The
  source inventory is in native-source-candidates/rust-crates.
- Neither of the other two official Qt Mesa 11.2.2 archives matched the
  distributed DLL SHA-256 either: unsigned
  d303dd60bbf11418063f4bb72292e481ca1e88d84915fbd049a21666b92c0ee0;
  signed bca15d37fdd6dcec34a01459f7710a572b9eb7f6f8b5d382a8d66c65d65b16d5.
