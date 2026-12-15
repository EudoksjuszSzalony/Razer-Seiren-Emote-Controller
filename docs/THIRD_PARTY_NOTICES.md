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

WebView2 SDK 1.0.2957.106: all five packaged Microsoft SDK DLLs were
matched byte-for-byte with the official NuGet package. Its accompanying
LICENSE.txt and NOTICE.txt are reproduced as WebView2-LICENSE.txt and
WebView2-NOTICE.txt. The browser runtime itself is not packaged.
https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.2957.106

The UI design specification identifies Lucide as an icon reference.
For conservative attribution the Lucide ISC and Feather MIT notices
are provided as lucide-LICENSE.txt and feather-LICENSE.txt. This does
not establish exact provenance of every customized SVG.
https://github.com/lucide-icons/lucide
https://github.com/feathericons/feather

The distribution notice collector also preserves upstream CycloneDX
SBOMs and dual-license texts (including LICENSE.APACHE and LICENSE.BSD).

## Obtaining source and changing Qt libraries

For a published SEC 2.0.0 release, download the matching
`SeirenEmoteController_Source_2.0.0.zip` from the same GitHub Release
as the installer, without additional charge. It contains SEC-source.zip,
the Qt and PySide/Shiboken source archives, dependency source archives,
build instructions and the checksum manifest. Source archive details are
recorded in Licenses/source-notice-inventory.json in the installation.
Qt third-party attribution JSON files are retained alongside the license
texts; the origin manifest identifies their original paths.

To experiment with a compatible modified Qt library, close SEC and copy
the whole installed application directory to a writable test directory.
Build the matching Qt 6.12.1 module from the supplied source using the
upstream CMake/configure instructions for Windows x64; build PySide6 and
Shiboken6 against that Qt if changing the bindings or their ABI.
Replace the compatible DLL(s) in the copied _internal/PySide6 tree,
keeping the original names and matching plugin and dependency versions.
Launch SeirenEmoteController.exe from that copied directory. Back up
the original binaries; the updater may replace modified files during
a subsequent installation. SEC does not require the unchanged release
hash of these DLLs at application startup. The distribution build checks
are separate from the user's ability to modify their own copy.
The complete application and update-helper build scripts are included in
SEC-source.zip; users may rebuild them with modified compatible sources.
See the upstream Qt for Python build guide at
https://doc.qt.io/qtforpython-6/building_from_source/index.html.
