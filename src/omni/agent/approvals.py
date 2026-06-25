"""Approval queue + persistent rule system.

The Codex chat tab (and the Code tab terminal) gate shell exec, file patches,
MCP elicitation, and permission scopes behind an explicit user approval.
This module owns the SQLite tables (created in `omni.agent.store`) and
provides the API the daemon routers use.

Lifecycle:
    1. Tool caller calls ``request(kind, payload)`` -> ``approval_id``
    2. Daemon broadcasts ``approval/requested`` over WS
    3. Frontend shows overlay; user decides; calls ``decide(id, allow, ...)``
    4. Caller polls ``await_resolved(id)`` to learn the decision
    5. If ``remember=True`` and ``allow``, the rule persists and auto-allows
       matching future requests.
"""
from __future__ import annotations

import fnmatch
import json
import re
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable

from omni.agent.store import Approval, get_agent_store


# ----- kinds --------------------------------------------------------------

KIND_EXEC = "exec"
KIND_PATCH = "patch"
KIND_MCP = "mcp"
KIND_PERMISSIONS = "permissions"

ALL_KINDS = {KIND_EXEC, KIND_PATCH, KIND_MCP, KIND_PERMISSIONS}


# ----- public API ---------------------------------------------------------

def request(kind: str, payload: dict) -> Approval:
    """Create a pending approval row and return it (with id)."""
    if kind not in ALL_KINDS:
        raise ValueError(f"unknown approval kind: {kind}")
    store = get_agent_store()
    a = Approval(
        id=uuid.uuid4().hex[:12],
        kind=kind,
        payload=payload,
        created_at=time.time(),
    )
    with store._cur() as c:
        c.execute(
            "INSERT INTO agent_approvals(id, kind, payload, decision, created_at) "
            "VALUES (?,?,?, 'pending', ?)",
            (a.id, a.kind, json.dumps(a.payload), a.created_at),
        )
    return a


def get(approval_id: str) -> Approval | None:
    store = get_agent_store()
    with store._cur() as c:
        r = c.execute(
            "SELECT * FROM agent_approvals WHERE id = ?", (approval_id,)
        ).fetchone()
        if not r:
            return None
        return _row_to_approval(r)


def decide(approval_id: str, allow: bool, decided_by: str = "user",
           reason: str | None = None, remember: bool = False) -> Approval | None:
    """Set the decision; optionally persist a rule for future auto-allow."""
    store = get_agent_store()
    a = get(approval_id)
    if not a or a.decision != "pending":
        return a
    a.decision = "allow" if allow else "deny"
    a.decided_by = decided_by
    a.reason = reason
    a.decided_at = time.time()
    with store._cur() as c:
        c.execute(
            "UPDATE agent_approvals SET decision=?, decided_by=?, reason=?, decided_at=? WHERE id=?",
            (a.decision, a.decided_by, a.reason, a.decided_at, a.id),
        )
    if remember and allow:
        pattern = _payload_to_pattern(a.kind, a.payload)
        if pattern:
            _add_rule(a.kind, pattern, "allow")
    return a


def list_pending(kind: str | None = None) -> list[Approval]:
    store = get_agent_store()
    with store._cur() as c:
        if kind:
            rs = c.execute(
                "SELECT * FROM agent_approvals WHERE decision='pending' AND kind=? "
                "ORDER BY created_at ASC", (kind,)
            ).fetchall()
        else:
            rs = c.execute(
                "SELECT * FROM agent_approvals WHERE decision='pending' "
                "ORDER BY created_at ASC"
            ).fetchall()
        return [_row_to_approval(r) for r in rs]


def list_rules() -> list[dict]:
    store = get_agent_store()
    with store._cur() as c:
        rs = c.execute("SELECT * FROM agent_rules ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rs]


def check_rule(kind: str, payload: dict) -> str | None:
    """If a stored rule matches `payload`, return 'allow' or 'deny'. Else None."""
    store = get_agent_store()
    with store._cur() as c:
        rs = c.execute(
            "SELECT * FROM agent_rules WHERE kind=? AND decision='allow'",
            (kind,),
        ).fetchall()
        for r in rs:
            pattern = r["pattern"]
            if _match_payload(kind, payload, pattern):
                return "allow"
    return None


# ----- internals ----------------------------------------------------------

def _row_to_approval(r) -> Approval:
    try:
        payload = json.loads(r["payload"])
    except Exception:
        payload = {}
    return Approval(
        id=r["id"], kind=r["kind"], payload=payload,
        decision=r["decision"], decided_by=r["decided_by"],
        reason=r["reason"], created_at=r["created_at"],
        decided_at=r["decided_at"],
    )


def _payload_to_pattern(kind: str, payload: dict) -> str | None:
    """Turn a payload into a matchable pattern string (glob/regex)."""
    if kind == KIND_EXEC:
        return payload.get("command") or payload.get("cmd")
    if kind == KIND_PATCH:
        return payload.get("path")
    if kind == KIND_MCP:
        return payload.get("server") or payload.get("tool")
    if kind == KIND_PERMISSIONS:
        return payload.get("scope") or payload.get("permission")
    return None


def _match_payload(kind: str, payload: dict, pattern: str) -> bool:
    """Match payload against a stored pattern (supports fnmatch globs)."""
    candidate = _payload_to_pattern(kind, payload) or ""
    if not candidate:
        return False
    # Try fnmatch glob first, then regex (for `^...$` patterns).
    if fnmatch.fnmatch(candidate, pattern):
        return True
    try:
        return re.search(pattern, candidate) is not None
    except re.error:
        return False


def _add_rule(kind: str, pattern: str, decision: str) -> None:
    store = get_agent_store()
    with store._cur() as c:
        c.execute(
            "INSERT INTO agent_rules(id, kind, pattern, decision, scope, created_at) "
            "VALUES (?,?,?,?, 'workspace', ?)",
            (uuid.uuid4().hex[:12], kind, pattern, decision, time.time()),
        )


# ----- broadcaster (set by daemon at startup) -----------------------------

# A callback that the daemon wires up so every new approval + decision
# is broadcast over the active WS connection.
_broadcaster: Callable[[str, dict], None] | None = None
_broadcaster_lock = threading.Lock()


def set_broadcaster(fn: Callable[[str, dict], None] | None) -> None:
    global _broadcaster
    with _broadcaster_lock:
        _broadcaster = fn


def broadcast(event: str, payload: dict) -> None:
    with _broadcaster_lock:
        cb = _broadcaster
    if cb is not None:
        try:
            cb(event, payload)
        except Exception:
            pass
