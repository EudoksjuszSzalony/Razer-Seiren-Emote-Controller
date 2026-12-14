# SEC 2.0.0 release candidate validation (2026-12-14)

This is engineering evidence, not a declaration of final redistribution approval.

## Windows validation

The project owner confirmed successful clean Windows installation after Microsoft VC Runtime installation and a successful upgrade from the previous stable SEC release, on candidate r7. The owner additionally confirmed that the interactive installer refuses installation without the required VC Runtime, with the expected version and Microsoft URL shown in the setup dialog. Silent-mode logging was not separately confirmed by the owner.

RCU-OPSL r7: 151 unit tests passed; the installer (57,760,429 bytes) SHA-256 is `866f61704f1d4b7c2c790694452cef1cf2429230aa7142609ba4b2d1e340bafe`. Matching source bundle SHA-256: `f833c4a10922c420182e7c12f1d0e915fe341861b4f06f90cbc96042857a46a6`. No app-local VC Runtime DLLs; updater CArchive contains no VC runtime DLL entries.

## Source and dependency review

- Qt 6.12.1 and PySide6/Shiboken 6.12.1 report shared, dynamic release build, MSVC 2022. Official wheel binary comparison includes the complete packaged Qt payload; no mismatches/unknowns in frozen-payload.json. The six official version-matched source archives are included.
- Mesa Windows DLL: all eight PE sections and normalized mapped image match the official Qt 11.2.2 DLL; full-file hash differs by signing metadata. MIT/Boost attribution and LLVM license texts are present. Exact historical build patches have not been independently recovered.
- Pillow 12.3.0 runtime confirms AVIF encoder AOM 3.14.1 and decoder dav1d 1.5.3-0-gb546257. Its Windows build recipe selects local AOM, dav1d, libyuv and libsharpyuv. The libavif 1.4.2 CMake modules pin the above versions, libyuv commit 644251f252a84bf8ce91ff0aca86a9b16b069ab8 and libwebp v1.6.0 (already present). The new source bundle must include the three missing pinned source archives and their COPYRIGHT/LICENSE/PATENTS notices, with inventory. RAQM, libimagequant and XCB are not enabled in the Windows wheel.
- Inno Setup 6 installed license permits commercial and noncommercial use and redistribution subject to preserving existing notices; acknowledgment is appreciated. Its existing installer credits must remain intact.
- Windows system VC Runtime is obtained separately from Microsoft. The installer does not distribute it.

## Release gate

An r8 rebuild is required for the AVIF notices and updated release notes. The application behavior has not intentionally changed. Retest the resulting installer/notice binding and rerun the automated tests. The earlier r7 practical results do not prove an untested r8 binary is identical.

Do not approve the gate solely on this record. Exact upstream wheel build flags/patch provenance and completeness of all native license notices remain to be reviewed; production signing and public publication require the protected release environment.

References:
- https://www.qt.io/development/open-source-lgpl-obligations
- https://wiki.qt.io/MesaLlvmpipe
- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files
- https://jrsoftware.org/inno-setup
