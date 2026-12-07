# SEC Studio — third-party notices (release candidate)

SEC is licensed under GPL-3.0; the application source is maintained at
https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller.

Studio uses Qt for Python (PySide6/shiboken6) and dynamically loaded Qt
libraries. Qt components have individual license terms; see GPL-3.0.txt,
LGPL-3.0.txt and GPL-2.0.txt and the component notices included here.
Recipients retain their applicable rights to inspect, modify, replace and
debug those libraries.

The build-inventory.json records the actual binary hashes and Python
build-environment distribution versions. Python-distributions contains
available upstream wheel notices, including build-only dependencies;
presence in this list does not imply the component is distributed.
Commercial license notices from wheels do not constitute a commercial
Qt license grant to SEC.

For a public release, the distributor must verify the complete matching
corresponding source and applicable third-party notices, including Qt
bundled third-party code, Python runtime and frozen helper dependencies.
Provide corresponding source alongside the binaries and instructions to
rebuild/replace the libraries as applicable. The upstream references below
are review starting points, not a substitute for that distribution step.

- https://www.qt.io/development/open-source-lgpl-obligations
- https://doc.qt.io/qt-6/licensing.html
- https://code.qt.io/cgit/pyside/pyside-setup.git/
- https://download.qt.io/archive/qt/

This candidate notice bundle is not a declaration of completed legal review.

The proxy_tools 0.1.0 wheel omits its license file; its installed source
matches the source distribution and upstream commit
db43f1e35d4f90a65c5a4d56d9e9af88212ec6e6 (jtushman/proxy_tools).
Its source header identifies BSD, despite the wheel's MIT classifier.
The upstream BSD notice is reproduced in proxy_tools-0.1.0-BSD.txt.
