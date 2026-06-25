"""Static-file serving for the frontend (used by the daemon when a built
`frontend/dist` exists).
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


def mount_frontend(app: FastAPI, dist_dir: str | Path) -> None:
    p = Path(dist_dir)
    if not p.exists():
        return
    app.mount("/", StaticFiles(directory=str(p), html=True), name="static")
