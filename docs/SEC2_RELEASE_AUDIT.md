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
