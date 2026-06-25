"""REST endpoints for the agent runtime (Codex-style chat + VSCode-style code).

Mounts under `/v1/agent/*` and registers alongside the existing REST router.
"""
from __future__ import annotations

import json
import time
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query
from pydantic import BaseModel, Field

from omni.agent import approvals as approvals_mod
from omni.agent import exec_ops
from omni.agent import fs_ops
from omni.agent import modes as modes_mod
from omni.agent import sessions as sessions_mod
from omni.agent import skills as skills_mod
from omni.agent import watcher
from omni.agent.store import get_agent_store


router = APIRouter(prefix="/v1/agent")


# ----- Filesystem ---------------------------------------------------------

class FsReadRequest(BaseModel):
    path: str


class FsWriteRequest(BaseModel):
    path: str
    content: str
    create_dirs: bool = True


class FsPatchRequest(BaseModel):
    path: str
    unified_diff: str


class FsListRequest(BaseModel):
    root: str | None = None
    max_depth: int = 4
    include_hidden: bool = False


class FsSearchRequest(BaseModel):
    query: str
    root: str | None = None
    glob: str | None = None
    regex: bool = False
    ctx: int = 2
    max_hits: int = 200


class FsFuzzyRequest(BaseModel):
    query: str
    root: str | None = None
    k: int = 20


@router.post("/fs/list")
def fs_list(req: FsListRequest) -> dict:
    try:
        tree = fs_ops.list_tree(req.root, req.max_depth, req.include_hidden)
        return tree.to_dict()
    except fs_ops.AgentSecurityError as e:
        raise HTTPException(403, str(e))


@router.post("/fs/read")
def fs_read(req: FsReadRequest) -> dict:
    try:
        return fs_ops.read_file(req.path)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except IsADirectoryError as e:
        raise HTTPException(400, str(e))
    except fs_ops.AgentSecurityError as e:
        raise HTTPException(403, str(e))


@router.post("/fs/write")
def fs_write(req: FsWriteRequest) -> dict:
    try:
        return fs_ops.write_file(req.path, req.content, req.create_dirs)
    except fs_ops.AgentSecurityError as e:
        raise HTTPException(403, str(e))


@router.post("/fs/apply_patch")
def fs_apply_patch(req: FsPatchRequest) -> dict:
    try:
        return fs_ops.apply_patch(req.path, req.unified_diff)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except fs_ops.AgentSecurityError as e:
        raise HTTPException(403, str(e))


@router.post("/fs/search")
def fs_search(req: FsSearchRequest) -> dict:
    try:
        hits = fs_ops.search_text(
            req.query, req.root, req.glob, req.regex, req.ctx, req.max_hits,
        )
        return {"hits": hits, "count": len(hits)}
    except fs_ops.AgentSecurityError as e:
        raise HTTPException(403, str(e))


@router.post("/fs/fuzzy")
def fs_fuzzy(req: FsFuzzyRequest) -> dict:
    paths = fs_ops.list_flat(req.root, max_depth=6)
    matches = fs_ops.fuzzy_match(req.query, paths, k=req.k)
    return {"matches": matches, "total_paths": len(paths)}


@router.get("/fs/root")
def fs_root() -> dict:
    p = fs_ops.get_trusted_root()
    return {"root": str(p), "exists": p.exists()}


# ----- Exec / approval ----------------------------------------------------

class ExecRequest(BaseModel):
    command: str
    cwd: str = "."
    timeout_s: int = 120
    env: dict = Field(default_factory=dict)
    thread_id: str | None = None
    approval_id: str | None = None


class ApprovalDecision(BaseModel):
    approval_id: str
    allow: bool
    decided_by: str = "user"
    reason: str | None = None
    remember: bool = False


class ApprovalCreate(BaseModel):
    kind: str
    payload: dict


@router.post("/exec")
async def exec_run(req: ExecRequest) -> dict:
    """Run a shell command. Honours the approval gate.

    The frontend issues an approval via POST /approval/decide (or directly
    supplies an already-decided `approval_id`), then calls /exec.
    """
    er = exec_ops.ExecRequest(
        command=req.command, cwd=req.cwd, timeout_s=req.timeout_s,
        env=req.env, approval_id=req.approval_id, thread_id=req.thread_id,
    )
    events: list[dict] = []
    async for ev in exec_ops.run(er):
        events.append(ev.to_dict())
        # Auto-stop if pending_approval came back without one in hand.
        if ev.kind == "pending_approval":
            return {"status": "pending_approval",
                    "approval_id": ev.data.get("approval_id"),
                    "events": events}
    return {"status": "ok", "events": events}


@router.post("/exec/kill")
def exec_kill(exec_id: str = Body(..., embed=True)) -> dict:
    ok = exec_ops.kill(exec_id)
    return {"killed": ok}


@router.get("/exec/running")
def exec_list_running() -> dict:
    return {"running": exec_ops.list_running()}


@router.post("/approval/request")
def approval_request(req: ApprovalCreate) -> dict:
    if req.kind not in approvals_mod.ALL_KINDS:
        raise HTTPException(400, f"unknown kind: {req.kind}")
    a = approvals_mod.request(req.kind, req.payload)
    approvals_mod.broadcast("approval/requested", {"approval": a.to_dict()})
    return a.to_dict()


@router.post("/approval/decide")
def approval_decide(req: ApprovalDecision) -> dict:
    a = approvals_mod.decide(
        req.approval_id, req.allow, req.decided_by, req.reason, req.remember,
    )
    if a is None:
        raise HTTPException(404, "approval not found or already decided")
    approvals_mod.broadcast("approval/resolved", {"approval": a.to_dict()})
    return a.to_dict()


@router.get("/approval/pending")
def approval_pending(kind: str | None = None) -> dict:
    rows = approvals_mod.list_pending(kind)
    return {"pending": [a.to_dict() for a in rows]}


@router.get("/approval/rules")
def approval_rules() -> dict:
    return {"rules": approvals_mod.list_rules()}


# ----- Threads ------------------------------------------------------------

class ThreadCreate(BaseModel):
    name: str = "New thread"
    cwd: str = "."
    mode: str = "default"
    model: str | None = None
    parent_id: str | None = None


class ThreadRename(BaseModel):
    name: str


class ThreadSetMode(BaseModel):
    mode: str


class ThreadArchive(BaseModel):
    archived: bool = True


class MessageAppend(BaseModel):
    role: str
    content: str
    tool_name: str | None = None
    tool_payload: dict | None = None
    provider: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    message_id: str | None = None


@router.post("/thread/start")
def thread_start(req: ThreadCreate) -> dict:
    t = sessions_mod.create(req.name, req.cwd, req.mode, req.model, req.parent_id)
    return t.to_dict()


@router.get("/thread/list")
def thread_list(include_archived: bool = False, limit: int = 200) -> dict:
    return {"threads": [t.to_dict() for t in sessions_mod.list_all(include_archived, limit)]}


@router.get("/thread/{thread_id}")
def thread_get(thread_id: str) -> dict:
    t = sessions_mod.get(thread_id)
    if not t:
        raise HTTPException(404, "thread not found")
    return t.to_dict()


@router.post("/thread/{thread_id}/rename")
def thread_rename(thread_id: str, req: ThreadRename) -> dict:
    if not sessions_mod.rename(thread_id, req.name):
        raise HTTPException(404, "thread not found")
    return sessions_mod.get(thread_id).to_dict()


@router.post("/thread/{thread_id}/mode")
def thread_mode(thread_id: str, req: ThreadSetMode) -> dict:
    if req.mode not in modes_mod.MODES:
        raise HTTPException(400, f"unknown mode: {req.mode}")
    if not sessions_mod.set_mode(thread_id, req.mode):
        raise HTTPException(404, "thread not found")
    return sessions_mod.get(thread_id).to_dict()


@router.post("/thread/{thread_id}/archive")
def thread_archive(thread_id: str, req: ThreadArchive) -> dict:
    if not sessions_mod.archive(thread_id, req.archived):
        raise HTTPException(404, "thread not found")
    return sessions_mod.get(thread_id).to_dict()


@router.delete("/thread/{thread_id}")
def thread_delete(thread_id: str) -> dict:
    if not sessions_mod.delete(thread_id):
        raise HTTPException(404, "thread not found")
    return {"deleted": thread_id}


@router.post("/thread/{thread_id}/fork")
def thread_fork(thread_id: str, name: str | None = None) -> dict:
    t = sessions_mod.fork(thread_id, name)
    if not t:
        raise HTTPException(404, "parent thread not found")
    return t.to_dict()


@router.get("/thread/{thread_id}/messages")
def thread_messages(thread_id: str, limit: int = 1000) -> dict:
    return {"messages": [m.to_dict() for m in sessions_mod.list_messages(thread_id, limit)]}


@router.post("/thread/{thread_id}/messages")
def thread_message_append(thread_id: str, req: MessageAppend) -> dict:
    if not sessions_mod.get(thread_id):
        raise HTTPException(404, "thread not found")
    m = sessions_mod.append(
        thread_id, req.role, req.content, req.tool_name, req.tool_payload,
        req.provider, req.tokens_in, req.tokens_out, req.message_id,
    )
    return m.to_dict()


# ----- Skills / modes -----------------------------------------------------

@router.get("/skill/list")
def skill_list() -> dict:
    return {"skills": [s.to_dict() for s in skills_mod.list_skills()]}


@router.get("/skill/{name}")
def skill_get(name: str) -> dict:
    s = skills_mod.get(name)
    if not s:
        raise HTTPException(404, "skill not found")
    return s.to_dict()


@router.post("/skill/install")
def skill_install(path: str = Body(..., embed=True)) -> dict:
    s = skills_mod.register_user_skill(path)
    if not s:
        raise HTTPException(400, "could not read skill file")
    return s.to_dict()


@router.get("/mode/list")
def mode_list() -> dict:
    return {"modes": [m.__dict__ for m in modes_mod.list_modes()]}


# ----- Watcher / status ---------------------------------------------------

@router.post("/watch/start")
def watch_start(thread_id: str = Body(..., embed=True)) -> dict:
    ok = watcher.start(thread_id)
    return {"started": ok, **watcher.status()}


@router.post("/watch/stop")
def watch_stop() -> dict:
    watcher.stop()
    return {"stopped": True, **watcher.status()}


@router.get("/status")
def agent_status() -> dict:
    return {
        **sessions_mod.stats(),
        "running_execs": len(exec_ops.list_running()),
        **watcher.status(),
        "trusted_root": str(fs_ops.get_trusted_root()),
    }
