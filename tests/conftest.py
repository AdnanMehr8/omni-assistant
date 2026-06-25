"""Pytest fixtures for the OMNI-ASSISTANT test suite.

The daemon writes memory + job data into a sqlite file under
`data/omni.db`. We redirect that to a per-test temporary file so tests
can run in parallel without corrupting each other.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

# Make `omni.*` importable when tests are invoked from the project root.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture
def tmp_omni_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Redirect OMNI settings (data dir) to a per-test tmp directory."""
    monkeypatch.setenv("OMNI_HOME", str(tmp_path))
    monkeypatch.setenv("OMNI_LIVE", "0")
    return tmp_path
