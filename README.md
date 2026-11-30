# Safety Player

**A free video and DVD player for Windows with customizable scene skipping and audio muting.**

Safety Player is a desktop media player that allows users to manually create markers to skip specific video scenes or temporarily mute audio during playback.

The application is designed to give users greater control over their viewing experience.

## Features

- Play local video files in common formats.
- Play DVDs with audio and subtitle track selection.
- Create and edit custom playback markers.
- Automatically skip selected video segments.
- Temporarily mute audio during selected segments.
- Display markers on the playback timeline.
- Save and load markers for individual videos and DVDs.
- Use keyboard shortcuts for faster navigation.
- Access the built-in help guide.

## How it works

Safety Player supports two main marker types:

**VIDEO markers:** Skip selected portions of a video automatically.

**AUDIO markers:** Temporarily mute the audio during selected portions.

Markers can be created manually by selecting their start and end positions.

## System requirements

- Windows 10 or Windows 11.
- A compatible video file or DVD drive for DVD playback.

## Installation

A Windows installer and a portable version are planned for the GitHub Releases section.

## Technologies

Safety Player is developed using:

- Python
- PySide6 (Qt)
- MPV media player

## Current version

**Version 1.0.0 — Manual marker edition**

This version supports manual marker creation and playback filtering.

Automatic AI-based content detection is not included in this release.

## License

Copyright (c) 2026 Francesco Spagnolo

Safety Player's original source code is licensed under the
GNU General Public License version 3 (GPL-3.0-only).

See the LICENSE file for the complete license text.

Third-party components retain their respective licenses.
## Windows installer

Safety Player provides an online Windows installer.

The installer downloads Python, PySide6, Shiboken6,
python-mpv and libmpv directly from their providers.

An internet connection is required during installation.
Local media playback works offline.

Installer build instructions are available in
[installer/README.md](installer/README.md).
