# Building Safety Player from Source

## 1. Requirements

- Windows 10 or Windows 11 (64-bit)
- Python 3.12.2
- Git
- PowerShell
- A compatible 64-bit libmpv build with DVD support

## 2. Download the source code

Clone the Safety Player repository or download its source code from GitHub.

Open a PowerShell terminal in the project directory.

## 3. Create a virtual environment

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 4. Install Python dependencies

```powershell
python -m pip install -r requirements.txt
```

## 5. Install libmpv

Safety Player requires a compatible 64-bit libmpv library with DVD playback support.

The required DLL must be placed at:

```text
app/lib/mpv/libmpv-2.dll
```

Third-party binaries are not included in the source repository.

The tested libmpv version and its provenance are documented in THIRD_PARTY_LICENSES.md.

Instructions for obtaining a verified compatible build are pending.

## 6. Run Safety Player from source

```powershell
python -m app.main
```

## 7. Build the Windows executable

```powershell
python -m PyInstaller --clean --noconfirm AI_Safety_Player_Release.spec
```

The executable and its dependencies will be generated in:

```text
dist/Safety_Player_Release/
```

Keep Safety_Player.exe and the _internal directory together.

## 8. License and redistribution

Safety Player's original source code is licensed under GPL-3.0-only.

Third-party components retain their respective licenses.

Anyone redistributing a compiled version must comply with all applicable third-party licensing requirements, including corresponding source code obligations where applicable.

See LICENSE and THIRD_PARTY_LICENSES.md for further information.
## Building the Windows installer

The installer uses an isolated Python Embeddable
3.14.10 runtime.

For detailed instructions, see
[installer/README.md](installer/README.md).
