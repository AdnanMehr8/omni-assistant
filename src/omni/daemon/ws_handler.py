"""WebSocket handler — /ws bidirectional chat stream + feedback + job events
+ agent runtime broadcasts (exec chunks, fs changes, approval requests).

Set the broadcaster via `set_broadcaster()` so the agent runtime can
emit events without holding a reference to the active connection.
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
from typing import Any, Callable

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

log = logging.getLogger("omni.daemon.ws")
router = APIRouter()

# Active connections + a tiny fan-out hub.
_connections: set[WebSocket] = set()


async def _broadcast(event: str, payload: dict) -> None:
    """Send `{type: event, ...payload}` to every connected client."""
    if not _connections:
        return
    msg = json.dumps({"type": event, **payload})
    dead: list[WebSocket] = []
    for ws in list(_connections):
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections.discard(ws)


def set_broadcaster() -> Callable[[str, dict], None]:
    """Return a sync broadcaster that schedules `_broadcast` on the running loop.

    The actual loop is bound lazily — FastAPI mounts this from inside an async
    context, but tests/import-time calls may not have a loop yet. We create a
    new loop on demand the first time a broadcast happens if needed.
    """
    state: dict[str, Any] = {"loop": None}

    def _ensure_loop() -> asyncio.AbstractEventLoop:
        if state["loop"] is None or state["loop"].is_closed():
            try:
                state["loop"] = asyncio.get_running_loop()
            except RuntimeError:
                # No loop in this thread — create a fresh one and run forever.
                state["loop"] = asyncio.new_event_loop()
                threading.Thread(target=state["loop"].run_forever,
                                 daemon=True, name="omni-ws-loop").start()
        return state["loop"]

    def _sync_broadcast(event: str, payload: dict) -> None:
        try:
            loop = _ensure_loop()
            loop.call_soon_threadsafe(
                asyncio.ensure_future, _broadcast(event, payload)
            )
        except Exception:
            pass

    return _sync_broadcast


@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    _connections.add(ws)
    try:
        while True:
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
            except Exception:
                await ws.send_json({"type": "error", "error": "invalid_json"})
                continue
            mtype = msg.get("type")
            if mtype == "chat":
                await _handle_chat(ws, msg)
            elif mtype == "feedback":
                await _handle_feedback(ws, msg)
            elif mtype == "exec_kill":
                exec_id = msg.get("exec_id", "")
                from omni.agent import exec_ops
                ok = exec_ops.kill(exec_id)
                await ws.send_json({"type": "exec_kill_ack", "exec_id": exec_id, "killed": ok})
            elif mtype == "approval_decide":
                from omni.agent import approvals as ap
                a = ap.decide(
                    msg.get("approval_id", ""),
                    bool(msg.get("allow", True)),
                    msg.get("decided_by", "user"),
                    msg.get("reason"),
                    bool(msg.get("remember", False)),
                )
                await ws.send_json({
                    "type": "approval_decide_ack",
                    "approval_id": msg.get("approval_id"),
                    "decision": a.decision if a else "not_found",
                })
            elif mtype == "ping":
                await ws.send_json({"type": "pong"})
            else:
                await ws.send_json({"type": "error", "error": f"unknown type: {mtype}"})
    except WebSocketDisconnect:
        _connections.discard(ws)
        return


async def _handle_chat(ws: WebSocket, msg: dict) -> None:
    """Handle a streaming chat turn.

    Sprint 1.9: persist the full Q/A to memory *before* the `done` event and
    return the real `content_hash` as `message_id`. This makes the
    `feedback` round-trip a no-op rather than a "not_found" — the frontend
    can pipe the same id back via `POST /feedback` (or WS `type=feedback`)
    and the memory store will actually be updated.
    """
    from omni.config import get_settings
    from omni.router.catalog import ProviderRegistry
    from omni.ratelimit.manager import RateLimitManager
    from omni.router.router import ModelRouter
    from omni.memory.store import ContinuousLearning
    from omni.memory.search import SearchOrchestrator
    s = get_settings()
    registry = ProviderRegistry.load()
    rm = RateLimitManager(registry)
    r = ModelRouter(registry, rm)
    messages = list(msg.get("messages") or [])  # keep history verbatim
    use_memory = msg.get("use_memory", True)
    if use_memory and messages:
        so = SearchOrchestrator(ContinuousLearning(db_path=s.storage.db_path, chroma_path=None))
        # Sprint 1.10: only the last user turn is augmented; previous turns
        # (assistant, system, earlier user) pass through unchanged.
        last_idx = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"),
            default=-1,
        )
        if last_idx >= 0:
            last_user = messages[last_idx]
            messages[last_idx] = {**last_user,
                                  "content": so.enhance_prompt(last_user.get("content", ""))}
    provider = r.route_request(task_complexity=msg.get("task_complexity", "low"),
                               modality=msg.get("modality", "text"),
                               urgency=msg.get("urgency", "normal"))

    # Stream chunks, assembling the full assistant reply client-side.
    full: list[str] = []
    for chunk in provider.stream(messages):
        full.append(chunk)
        await ws.send_json({"type": "chat", "chunk": chunk, "provider": provider.name})
    text = "".join(full)

    # Persist to memory. learn_from_interaction returns the Observation whose
    # content_hash is the stable id we can later match in /feedback.
    cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
    raw_messages = msg.get("messages") or []
    last_user = next((m for m in reversed(raw_messages) if m.get("role") == "user"), {"content": ""})
    obs = cl.learn_from_interaction(last_user.get("content", ""), text, provider.name, "none",
                                    task_type=msg.get("task_label", "general"))
    message_id = obs.content_hash if obs else ""

    await ws.send_json({"type": "chat", "done": True,
                        "provider": provider.name, "message_id": message_id})


async def _handle_feedback(ws: WebSocket, msg: dict) -> None:
    from omni.config import get_settings
    from omni.memory.store import ContinuousLearning
    s = get_settings()
    cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
    mid = msg.get("message_id", "")
    pos = bool(msg.get("positive", True))
    ok = cl.update_feedback(mid, "positive" if pos else "negative")
    await ws.send_json({"type": "feedback_ack", "message_id": mid, "learned": ok})
