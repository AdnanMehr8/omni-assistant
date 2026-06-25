"""Tests for omni.agent.exec_ops — shell command execution with approval gate."""
from __future__ import annotations

import asyncio

import pytest

from omni.agent import approvals as ap
from omni.agent import exec_ops


def test_request_and_decide_allow(isolated_db):
    a = ap.request(ap.KIND_EXEC, {"command": "echo hi"})
    assert a.decision == "pending"
    decided = ap.decide(a.id, allow=True, remember=True)
    assert decided.decision == "allow"
    assert ap.check_rule(ap.KIND_EXEC, {"command": "echo hi"}) == "allow"


def test_decide_deny(isolated_db):
    a = ap.request(ap.KIND_EXEC, {"command": "rm -rf /"})
    decided = ap.decide(a.id, allow=False, reason="nope")
    assert decided.decision == "deny"


def test_list_pending(isolated_db):
    a = ap.request(ap.KIND_EXEC, {"command": "x"})
    pending = ap.list_pending()
    assert any(p.id == a.id for p in pending)
    ap.decide(a.id, allow=True)
    assert all(p.id != a.id for p in ap.list_pending())


@pytest.mark.asyncio
async def test_run_simple_command(tmp_workspace, isolated_db):
    er = exec_ops.ExecRequest(command="echo hello-omni", cwd=".")
    # Auto-allow by pre-creating a rule.
    ap._add_rule(ap.KIND_EXEC, "echo *", "allow")
    events = []
    async for ev in exec_ops.run(er):
        events.append(ev)
        if ev.kind in ("done", "error"):
            break
    assert any(e.kind == "done" for e in events)
    assert any(e.data.get("exit") == 0 for e in events if e.kind == "done")


@pytest.mark.asyncio
async def test_run_blocks_without_approval(isolated_db, tmp_workspace):
    er = exec_ops.ExecRequest(command="echo blocked", cwd=".")
    events = []
    async for ev in exec_ops.run(er):
        events.append(ev)
        if ev.kind in ("pending_approval", "error"):
            break
    assert any(e.kind == "pending_approval" for e in events)
