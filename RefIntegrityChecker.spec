# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

docx_datas = collect_data_files("docx")
openpyxl_datas = collect_data_files("openpyxl")

extra_datas = []
bundled_rw = Path("data/retraction_watch.csv.gz")
if bundled_rw.exists():
    extra_datas.append((str(bundled_rw), "data"))

a = Analysis(
    ["gui_app.py"],
    pathex=["."],
    binaries=[],
    datas=[
        *extra_datas,
        *docx_datas,
        *openpyxl_datas,
    ],
    hiddenimports=[
        "pymupdf",
        "fitz",
        "docx",
        "lxml",
        "lxml._elementpath",
        "openpyxl",
        "tkinter",
        "tkinter.filedialog",
        "tkinter.messagebox",
        "tkinter.scrolledtext",
        "tkinter.ttk",
        *collect_submodules("refcheck"),
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib",
        "scipy",
        "pandas",
        "numpy.tests",
        "pytest",
        "IPython",
        "jupyter",
        "PyQt5",
        "PyQt6",
        "PySide6",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="RefIntegrityChecker-v1.1.0-win64",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
