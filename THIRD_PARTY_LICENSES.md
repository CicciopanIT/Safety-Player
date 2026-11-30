# Third-Party Software and Licenses

Safety Player is licensed under the GNU General Public License version 3 (GPL-3.0-only).

Safety Player uses third-party software components that retain their respective copyrights and licenses.

## MPV (libmpv)

- Version: v0.42.0-232-g1eab28e7b
- Component: libmpv-2.dll (123,817,984 bytes)
- Upstream license: GPL-2.0-or-later (default GPL configuration); the bundled FFmpeg build reports GPL-3.0-or-later. The complete binary license inventory remains under review.
- Official project: https://github.com/mpv-player/mpv
- Windows build provider: https://github.com/zhongfly/mpv-winbuild
- Build date: 2026-11-27 (standard x86_64 build, not the LGPL variant)
- Original archive: mpv-dev-x86_64-20261127-git-1eab28e7b5.7z
- Archive SHA-256: `93665B2C835588B2F3CEA5E2567A4031C4C06E3AACF3B6F2444B02D98CFC30DA`
- DLL SHA-256: `E74538BB92D78E0985218588B3861AB19254421C0E79449552A12C71A8E6470B`
- MPV source commit: `1eab28e7b5adab874dbe3dc5bb3883ec34be3d94`
- FFmpeg source commit: `7fdb4c23411c8dc0342f19b85a8729cd22afa0dc`
- FFmpeg official repository: https://github.com/FFmpeg/FFmpeg
- Embedded FFmpeg runtime version string: not yet independently recorded.

The standard Windows build provides video, audio and DVD playback. The archive checksum matches the provider's published checksum, and the DLL checksum matches the extracted original. All ten functional tests of the Python application passed, including DVD playback, audio and subtitle selection, and skip/mute markers. The packaged executable has not yet been retested with this DLL.

### Build provenance and source recovery

- Provider workflow revision: https://github.com/zhongfly/mpv-winbuild/tree/49520b9987f0e6dc7cf0db83634e45c416bd58b6
- Base build-system revision: https://github.com/shinchiro/mpv-winbuild-cmake/tree/7e36e1eab5094a642c5a3c1771551f06b5ec3224
- Build logs: standard 64-bit build (`64_logs`); FFmpeg configuration reports GPL version 3 or later, and MPV configuration reports GPL and DVD navigation enabled.

DVD-related source revisions recorded in the build summary:

| Component | Revision |
| --- | --- |
| libdvdcss | `811ce97a1d` |
| libdvdnav | `8147ccd35e` |
| libdvdread | `0f30df5312` |

The source recovery report records 86 repositories: 79 successful checkouts of the requested local build revisions and seven successful checkouts of upstream base revisions requiring local modifications. This is a build inventory, not proof that every listed component is incorporated in the DLL.

Eight library patches were applied locally:

- `curl-0001-libssh-include-scp-declarations.patch`
- `fontconfig-0001-Custom-changes-for-mpv-builds.patch`
- `fontconfig-0002-Do-not-use-dirent.h.patch`
- `libbs2b-0001-build-library-only.patch`
- `luajit-0001-add-win32-utf-8-filesystem-functions.patch`
- `mujs-0001-add-exe-to-binary-name.patch`
- `openssl-0001-workaround-missing-flag-in-mingw.patch`
- `spirv-cross-0001-static-linking-hacks.patch`

The build-system patch `0002-spirv-cross-shaderc-skip-unused-stuff.patch` was also applied and reverse-checked. These successful applications do not establish exact equivalence to the original build's local commits or uncommitted changes.

### Outstanding distribution requirements

Before distributing this DLL, verify the complete corresponding source, including applicable dependency sources, submodules, generated-source inputs, local modifications and build/install scripts; identify the actual bundled components and their applicable licenses and notices; and provide the required source and notices through a compliant distribution method. Upstream repository links and local source recovery alone do not establish compliance. DVD-related redistribution requirements must also be reviewed where applicable.

## Python MPV

- Package: mpv
- Version: 1.0.8
- Author: jaseg
- Project: https://github.com/jaseg/python-mpv
- Declared license: GPL-2.0-or-later OR LGPL-2.1-or-later

The GPL-2.0-or-later licensing option is selected for compatibility with Safety Player's GPLv3 license.

## PySide6, Qt and Shiboken

Packages:

- PySide6 6.11.2
- PySide6_Addons 6.11.2
- PySide6_Essentials 6.11.2
- shiboken6 6.11.2

Author: Qt for Python Team

Official project: https://www.qt.io/qt-for-python

Declared package licenses:

- LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only

The GPL-3.0-only licensing option is selected for the Python binding packages.

The individual licenses, copyright notices and corresponding source code of the distributed Qt modules and bundled dependencies must also be verified.

## Python

- Version: 3.12.2
- Official project: https://www.python.org/
- License information: https://docs.python.org/3/license.html

## PyInstaller

- Version: 6.22.3
- License: GPL-2.0-or-later with a special exception permitting the distribution of bundled applications, including commercial and non-free applications.
- Official project: https://pyinstaller.org/
- License information: https://pyinstaller.org/en/stable/license.html

## Distribution compliance

The Python package license declarations were checked using the metadata of the installed packages.

This document is a preliminary inventory of third-party components and does not replace their original license texts or copyright notices.

Before public binary distribution, all applicable license texts, copyright notices, corresponding source code and other redistribution requirements must be verified and provided as required.

## Online installer distribution

The Windows installer does not bundle Python,
PySide6, Shiboken6, python-mpv or libmpv binaries.

These components are downloaded directly from their
respective providers during installation.

All third-party components remain subject to their
respective licenses.

The installer scripts are licensed under GPL-3.0-only.
