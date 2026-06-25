"""Pytest fixtures for the agent runtime."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_workspace(tmp_path: Path, monkeypatch):
    """Point OMNI_AGENT_ROOT at a fresh temp dir for the duration of one test."""
    root = tmp_path / "workspace"
    root.mkdir()
    monkeypatch.setenv("OMNI_AGENT_ROOT", str(root))
    # Force the agent singletons to rebuild against the new path.
    from omni.agent import store as store_mod
    store_mod.reset_for_tests()
    yield root


@pytest.fixture
def isolated_db(tmp_path: Path, monkeypatch):
    """Use a fresh sqlite file for agent store tables."""
    db = tmp_path / "agent-test.db"
    monkeypatch.setenv("OMNI_DB_PATH", str(db))
    from omni.agent import store as store_mod
    from omni import config as cfg
    cfg.reload_settings()
    store_mod.reset_for_tests()
    yield db
