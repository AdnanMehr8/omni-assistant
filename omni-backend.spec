# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for bundling the OMNI Python backend into a single executable.

Usage:
    pyinstaller omni-backend.spec

The resulting binary (dist/omni-backend/omni-backend.exe on Windows) can be
launched directly by the Electron app instead of requiring a Python runtime.
"""
import sys
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.resolve()
SRC = ROOT / "src"
PKG = SRC / "omni"
CONFIG = ROOT / "config"
DATA = ROOT / "data"

# ── Collect all Python files from the omni package ────────────────────────
a = Analysis(
    [str(PKG / "__main__.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[
        # Include config YAML files
        (str(CONFIG / "providers.yaml"), "config"),
        (str(CONFIG / "routing_matrix.yaml"), "config"),
        (str(CONFIG / "jobs.yaml"), "config"),
        (str(CONFIG / "robotics.yaml"), "config"),
        # Include data directory
        (str(DATA / "examples"), "data/examples"),
        (str(DATA / "robots"), "data/robots"),
        (str(DATA / "defi_exploits.json"), "data"),
    ],
    hiddenimports=[
        # FastAPI + uvicorn
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.middleware",
        "uvicorn.middleware.wsgi",
        # FastAPI deps
        "starlette",
        "starlette.middleware",
        "starlette.middleware.cors",
        "starlette.staticfiles",
        "starlette.routing",
        "starlette.schemas",
        "pydantic",
        "pydantic.dataclasses",
        "httpx",
        "websockets",
        # Typer / CLI
        "typer",
        "rich",
        "rich.table",
        "rich.panel",
        "rich.progress",
        # YAML
        "yaml",
        # SQLite extensions
        "sqlite3",
        # Optional-but-good
        "watchdog",
        "watchdog.observers",
        "watchdog.tricks",
    ],
    hookspath=[],
    hooksconfig={},
    excludes=[
        "tkinter",
        "matplotlib",
        "PIL",
        "cv2",
        "torch",
        "tensorflow",
        "sentence_transformers",
        "chromadb",
        "celery",
        "redis",
    ],
    runtime_hooks=[],
)

# ── Options ────────────────────────────────────────────────────────────────
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="omni-backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,          # Show console window on Windows for daemon logs
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # Bundle everything into a single directory (not a single file) so
    # config/data files are accessible at runtime.
)

# ── Create a COLLECT step (produces a directory bundle) ───────────────────
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="omni-backend",
)

# ── Create a one-file bundle for simpler distribution (optional) ──────────
if sys.platform == "win32":
    # On Windows the COLLECT directory is fine; use `--onefile` alternative
    # if you prefer a single .exe.
    pass