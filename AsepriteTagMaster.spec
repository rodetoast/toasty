# -*- mode: python ; coding: utf-8 -*-

import ast
from pathlib import Path
import wordninja
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

wordninja_words = Path(wordninja.__file__).with_name('wordninja') / 'wordninja_words.txt.gz'
ui_assets = Path(SPECPATH) / 'assets'
exe_name = 'AsepriteTagMaster'

# Read the app constants without importing the Qt application during analysis.
source = ast.parse((Path(SPECPATH) / 'main.py').read_text(encoding='utf-8'))
metadata = {
    target.id: ast.literal_eval(node.value)
    for node in source.body if isinstance(node, ast.Assign)
    for target in node.targets if isinstance(target, ast.Name) and target.id in ('APP_NAME', 'APP_VERSION')
}
product_name = metadata['APP_NAME']
product_version = metadata['APP_VERSION']
file_version = f'{product_version}.0'
version_tuple = tuple(map(int, file_version.split('.')))
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_tuple, prodvers=version_tuple),
    kids=[
        StringFileInfo([StringTable('040904B0', [
            StringStruct('CompanyName', 'Southpaw Games'),
            StringStruct('FileDescription', product_name),
            StringStruct('FileVersion', file_version),
            StringStruct('InternalName', exe_name),
            StringStruct('OriginalFilename', f'{exe_name}.exe'),
            StringStruct('ProductName', product_name),
            StringStruct('ProductVersion', product_version),
        ])]),
        VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
    ],
)

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[(str(wordninja_words), 'wordninja'), (str(ui_assets), 'assets')],
    hiddenimports=[],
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
    name=exe_name,
    icon=str(ui_assets / 'product' / 'aseprite-tag-tools.ico'),
    version=version_info,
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
)
