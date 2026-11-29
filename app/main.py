import ctypes
import os
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

# Cartella contenente libmpv-2.dll
if getattr(sys, "frozen", False):
    # Esecuzione tramite PyInstaller
    base_path = sys._MEIPASS
    mpv_path = os.path.join(base_path, "app", "lib", "mpv")
else:
    # Esecuzione normale da VS Code
    base_path = os.path.dirname(__file__)
    mpv_path = os.path.join(base_path, "lib", "mpv")

# Verifica che la libreria MPV sia presente
dll_path = os.path.join(mpv_path, "libmpv-2.dll")

if not os.path.isfile(dll_path):
    raise FileNotFoundError(
        f"Libreria MPV non trovata: {dll_path}"
    )

# Rende la DLL visibile a python-mpv
os.environ["PATH"] = mpv_path + os.pathsep + os.environ["PATH"]

# Supporto DLL di Python 3.12
os.add_dll_directory(mpv_path)

import mpv

print("MPV versione:", mpv.MPV(vid="no").mpv_version)

from app.gui.main_window import MainWindow

def find_dvd_drive():
    """Restituisce il dispositivo della prima unità ottica rilevata."""
    DRIVE_CDROM = 5
    drives = ctypes.windll.kernel32.GetLogicalDrives()
    get_drive_type = ctypes.windll.kernel32.GetDriveTypeW

    for index in range(26):
        if drives & (1 << index):
            letter = chr(ord("A") + index)
            root = f"{letter}:\\"

            if get_drive_type(root) == DRIVE_CDROM:
                device = f"{letter}:"
                print(f"Unità DVD rilevata: {device}")
                return device

    print("Nessuna unità DVD rilevata.")
    return None

def main():
    app = QApplication(sys.argv)
    # Percorso dell'icona compatibile con PyInstaller
    if getattr(sys, "frozen", False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..")
        )

    icon_path = os.path.join(
        base_path,
        "assets",
        "Safety_Player.ico"
    )

    app.setWindowIcon(QIcon(icon_path))

    window = MainWindow()

    dvd_device = find_dvd_drive()
    window.dvd_device = dvd_device
    
    player = mpv.MPV(
    wid=int(window.video_widget.winId()),
    dvd_device=dvd_device,
    vo="gpu-next",
    gpu_api="d3d11",
    hwdec="no"
)

    window.player = player
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
