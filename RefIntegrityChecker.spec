# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

docx_datas = collect_data_files("docx")
openpyxl_datas = collect_data_files("openpyxl")
webview_datas = collect_data_files("webview")

extra_datas = []
bundled_rw = Path("data/retraction_watch.csv.gz")
if bundled_rw.exists():
    extra_datas.append((str(bundled_rw), "data"))

frontend_dist = Path("frontend/dist")
if frontend_dist.exists():
    extra_datas.append((str(frontend_dist), "frontend/dist"))

app_icon_ico = Path("assets/app-icon.ico")
if app_icon_ico.exists():
    extra_datas.append((str(app_icon_ico), "assets"))

a = Analysis(
    ["desktop_app.py"],
    pathex=["."],
    binaries=[],
    datas=[
        *extra_datas,
        *docx_datas,
        *openpyxl_datas,
        *webview_datas,
    ],
    hiddenimports=[
        "pymupdf",
        "fitz",
        "docx",
        "lxml",
        "lxml._elementpath",
        "openpyxl",
        "flask",
        "werkzeug",
        "jinja2",
        "webview",
        "clr",
        "tkinter",
        "tkinter.filedialog",
        "tkinter.messagebox",
        "tkinter.scrolledtext",
        "tkinter.ttk",
        *collect_submodules("refcheck"),
        *collect_submodules("webview"),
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
    name="RefIntegrityChecker-v2.0.1-win64",
    icon=str(app_icon_ico) if app_icon_ico.exists() else None,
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
