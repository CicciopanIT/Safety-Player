\# Safety Player – Windows Installer



\## Requirements



\- Windows 10 or Windows 11 (64-bit).

\- Inno Setup 6.

\- Git.

\- Windows PowerShell.

\- Internet connection during application installation.



Windows 11 has been tested. Windows 10 compatibility has not yet been independently validated.



\## Building the installer



Run the following PowerShell commands from the repository root:



```powershell

git archive --format=zip --output=installer/source.zip HEAD



Expand-Archive -Path installer/source.zip -DestinationPath installer/payload -Force



Remove-Item installer/source.zip

```



Open `installer/Safety\_Player.iss` with Inno Setup Compiler and compile the project.



The generated installer will be available in:



`installer/output/Safety\_Player\_Setup\_1.0.0.exe`



\## Dependencies



The installer downloads the following components directly from their respective providers:



\- Python Embeddable 3.14.10

\- PySide6 6.11.2

\- Shiboken6 6.11.2

\- python-mpv 1.0.8

\- libmpv, build dated November 27, 2026



These third-party binaries are not bundled in the Safety Player installer.



An internet connection is required during installation. Local media playback does not require an internet connection.



\## License



The Safety Player installer scripts are licensed under GPL-3.0-only.



Third-party components remain subject to their respective licenses. See the repository's `LICENSE` and `THIRD\_PARTY\_LICENSES.md` files for further information.
