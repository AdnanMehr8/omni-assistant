"""Thread + message store.

Mirrors Codex's `Thread` and message-rollout concepts. Threads are the
top-level unit the user sees in the resume picker; messages are an append-only
log scoped to a thread.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any

from omni.agent.store import AgentMessage, Thread, get_agent_store


# ---- Threads -------------------------------------------------------------

def create(name: str, cwd: str = ".", mode: str = "default",
           model: str | None = None, parent_id: str | None = None) -> Thread:
    store = get_agent_store()
    now = time.time()
    t = Thread(
        id=uuid.uuid4().hex[:12],
        name=name, cwd=cwd, mode=mode, model=model,
        created_at=now, updated_at=now, parent_id=parent_id,
    )
    with store._cur() as c:
        c.execute(
            "INSERT INTO agent_threads(id, name, cwd, mode, model, created_at, updated_at, archived, parent_id) "
            "VALUES (?,?,?,?,?,?,?,0,?)",
            (t.id, t.name, t.cwd, t.mode, t.model, t.created_at, t.updated_at, t.parent_id),
        )
    return t


def get(thread_id: str) -> Thread | None:
    store = get_agent_store()
    with store._cur() as c:
        r = c.execute("SELECT * FROM agent_threads WHERE id=?", (thread_id,)).fetchone()
        if not r:
            return None
        return _row_to_thread(r)


def list_all(include_archived: bool = False, limit: int = 200) -> list[Thread]:
    store = get_agent_store()
    with store._cur() as c:
        if include_archived:
            rs = c.execute(
                "SELECT * FROM agent_threads ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rs = c.execute(
                "SELECT * FROM agent_threads WHERE archived=0 ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row_to_thread(r) for r in rs]


def rename(thread_id: str, name: str) -> bool:
    store = get_agent_store()
    with store._cur() as c:
        c.execute(
            "UPDATE agent_threads SET name=?, updated_at=? WHERE id=?",
            (name, time.time(), thread_id),
        )
        return c.total_changes > 0


def set_mode(thread_id: str, mode: str) -> bool:
    store = get_agent_store()
    with store._cur() as c:
        c.execute(
            "UPDATE agent_threads SET mode=?, updated_at=? WHERE id=?",
            (mode, time.time(), thread_id),
        )
        return c.total_changes > 0


def archive(thread_id: str, archived: bool = True) -> bool:
    store = get_agent_store()
    with store._cur() as c:
        c.execute(
            "UPDATE agent_threads SET archived=?, updated_at=? WHERE id=?",
            (1 if archived else 0, time.time(), thread_id),
        )
        return c.total_changes > 0


def delete(thread_id: str) -> bool:
    store = get_agent_store()
    with store._cur() as c:
        c.execute("DELETE FROM agent_messages WHERE thread_id=?", (thread_id,))
        c.execute("DELETE FROM agent_threads WHERE id=?", (thread_id,))
        return c.total_changes > 0


def fork(thread_id: str, new_name: str | None = None) -> Thread | None:
    """Duplicate a thread (without its messages)."""
    parent = get(thread_id)
    if not parent:
        return None
    return create(
        name=new_name or f"{parent.name} (fork)",
        cwd=parent.cwd,
        mode=parent.mode,
        model=parent.model,
        parent_id=parent.id,
    )


def touch(thread_id: str) -> None:
    """Bump updated_at so the thread sorts to the top."""
    store = get_agent_store()
    with store._cur() as c:
        c.execute(
            "UPDATE agent_threads SET updated_at=? WHERE id=?",
            (time.time(), thread_id),
        )


# ---- Messages ------------------------------------------------------------

def append(thread_id: str, role: str, content: str,
           tool_name: str | None = None,
           tool_payload: dict | None = None,
           provider: str | None = None,
           tokens_in: int | None = None,
           tokens_out: int | None = None,
           message_id: str | None = None) -> AgentMessage:
    store = get_agent_store()
    m = AgentMessage(
        id=message_id or uuid.uuid4().hex[:12],
        thread_id=thread_id, role=role, content=content,
        tool_name=tool_name, tool_payload=tool_payload,
        provider=provider, tokens_in=tokens_in, tokens_out=tokens_out,
        ts=time.time(),
    )
    with store._cur() as c:
        c.execute(
            "INSERT INTO agent_messages(id, thread_id, role, content, tool_name, tool_payload, "
            "provider, tokens_in, tokens_out, ts) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (m.id, m.thread_id, m.role, m.content, m.tool_name,
             json.dumps(m.tool_payload) if m.tool_payload else None,
             m.provider, m.tokens_in, m.tokens_out, m.ts),
        )
        c.execute(
            "UPDATE agent_threads SET updated_at=? WHERE id=?",
            (m.ts, m.thread_id),
        )
    return m


def list_messages(thread_id: str, limit: int = 1000) -> list[AgentMessage]:
    store = get_agent_store()
    with store._cur() as c:
        rs = c.execute(
            "SELECT * FROM agent_messages WHERE thread_id=? ORDER BY ts ASC LIMIT ?",
            (thread_id, limit),
        ).fetchall()
        return [_row_to_message(r) for r in rs]


def stats() -> dict[str, int]:
    store = get_agent_store()
    with store._cur() as c:
        threads = c.execute("SELECT COUNT(*) n FROM agent_threads").fetchone()["n"]
        messages = c.execute("SELECT COUNT(*) n FROM agent_messages").fetchone()["n"]
        archived = c.execute("SELECT COUNT(*) n FROM agent_threads WHERE archived=1").fetchone()["n"]
    return {"threads": threads, "messages": messages, "archived": archived}


# ---- internals -----------------------------------------------------------

def _row_to_thread(r) -> Thread:
    return Thread(
        id=r["id"], name=r["name"], cwd=r["cwd"],
        mode=r["mode"], model=r["model"],
        created_at=r["created_at"], updated_at=r["updated_at"],
        archived=bool(r["archived"]), parent_id=r["parent_id"],
    )


def _row_to_message(r) -> AgentMessage:
    payload = None
    if r["tool_payload"]:
        try:
            payload = json.loads(r["tool_payload"])
        except Exception:
            payload = None
    return AgentMessage(
        id=r["id"], thread_id=r["thread_id"], role=r["role"],
        content=r["content"], tool_name=r["tool_name"],
        tool_payload=payload, provider=r["provider"],
        tokens_in=r["tokens_in"], tokens_out=r["tokens_out"],
        ts=r["ts"],
    )
