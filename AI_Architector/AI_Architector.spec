# -*- coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH)
datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "config.json"), "."),
    (str(ROOT / "settings" / "config.json"), "settings"),
    (str(ROOT / "knowledge" / "python_knowledge_store.json"), "knowledge"),
    (str(ROOT / "knowledge" / "mit_knowledge_store.json"), "knowledge"),
    (str(ROOT / "knowledge" / "store"), "knowledge/store"),
]
hiddenimports = collect_submodules("language")
hiddenimports += ["customtkinter", "PIL.ImageTk", "requests"]

analysis = Analysis(
    [str(ROOT / "desktop_main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "torch",
        "tensorflow",
        "huggingface_hub",
        "transformers",
        "IPython",
        "notebook",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="AI_Architector",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "app.ico"),
)

collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AI_Architector",
)
