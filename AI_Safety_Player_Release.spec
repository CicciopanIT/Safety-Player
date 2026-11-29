# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['launcher.py'],
    pathex=['.'],
    binaries=[('app/lib/mpv/libmpv-2.dll', 'app/lib/mpv')],
    datas=[('assets/Safety_Player.ico', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PySide6.QtPdf',
        'PySide6.QtPdfWidgets',
        'PySide6.QtQml',
        'PySide6.QtQuick',
        'PySide6.QtQuickWidgets',
        'PySide6.QtVirtualKeyboard',
    ],
    noarchive=False,
    optimize=0,
)
# =====================================================
# Esclusione dei componenti Qt non utilizzati
# =====================================================

excluded_binaries = {
    'qpdf.dll',
    'qtvirtualkeyboardplugin.dll',
    'qtuiotouchplugin.dll',
    'Qt6Pdf.dll',
    'Qt6VirtualKeyboard.dll',
    'Qt6Qml.dll',
    'Qt6QmlMeta.dll',
    'Qt6QmlModels.dll',
    'Qt6QmlWorkerScript.dll',
    'Qt6Quick.dll',
}

a.binaries = [
    entry for entry in a.binaries
    if entry[0].replace('\\', '/').split('/')[-1]
    not in excluded_binaries
]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Safety_Player',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon='assets/Safety_Player.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Safety_Player_Release',
)