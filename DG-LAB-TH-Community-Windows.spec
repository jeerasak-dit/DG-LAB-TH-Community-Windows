# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules, copy_metadata
from pathlib import Path

root = Path(SPECPATH)
appdir = root / 'app'
datas = [(str(appdir / name), '.') for name in ('app_logo.ico', 'app_logo.png', 'verified-devices.json')]
hiddenimports = []
datas += copy_metadata('bleak')
datas += copy_metadata('pyaudiowpatch')
hiddenimports += collect_submodules('bleak')

a = Analysis(
    [str(appdir / 'main.py')],
    pathex=[str(appdir)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DG-LAB-TH-Community-v1.0-Windows-Portable',
    version=str(root / 'dg_lab_version_info.txt'),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(appdir / 'app_logo.ico')],
)
