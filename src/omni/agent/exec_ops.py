"""Shell command execution with WS streaming + approval gate.

Patterned after Codex's `exec` tool (see `codex-main/codex-rs/exec/`) and
VS Code's terminal backend (`vscode-main/src/vs/workbench/contrib/terminal/`).
We don't link against the real xterm+node-pty stack here — that lives in the
Electron shell — but we expose a clean API that the daemon routers use to
stream stdout/stderr back to the frontend.
"""
from __future__ import annotations

import asyncio
import locale
import os
import shlex
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator, Callable

from omni.agent.approvals import KIND_EXEC, broadcast, check_rule, decide, get, request
from omni.agent.fs_ops import AgentSecurityError, _resolve_under_root, get_trusted_root


DEFAULT_TIMEOUT_S = 120
MAX_OUTPUT_BYTES = 5 * 1024 * 1024  # 5 MiB cap per stream

# Windows subprocesses use the system code page (e.g., cp1252), not UTF-8.
# Detect it at import time so _pump() can fall back gracefully.
_SUBPROCESS_ENCODING = locale.getpreferredencoding(do_setlocale=False)
if _SUBPROCESS_ENCODING.upper() in ("UTF-8", "UTF8"):
    _SUBPROCESS_ENCODING = "utf-8"


@dataclass
class ExecRequest:
    command: str
    cwd: str = "."
    timeout_s: int = DEFAULT_TIMEOUT_S
    env: dict = field(default_factory=dict)
    approval_id: str | None = None
    thread_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "command": self.command,
            "cwd": self.cwd,
            "timeout_s": self.timeout_s,
            "env": self.env,
            "approval_id": self.approval_id,
            "thread_id": self.thread_id,
        }


@dataclass
class ExecEvent:
    kind: str                # 'started' | 'chunk' | 'done' | 'error' | 'kill'
    exec_id: str
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"kind": self.kind, "exec_id": self.exec_id, **self.data}


# Active running children + their event queues.
_running: dict[str, "RunningExec"] = {}


@dataclass
class RunningExec:
    exec_id: str
    process: asyncio.subprocess.Process
    started_at: float
    command: str
    cwd: str
    thread_id: str | None
    approval_id: str | None
    queue: asyncio.Queue[ExecEvent]
    output_bytes: int = 0
    task: asyncio.Task | None = None


# -----------------------------------------------------------------------------
# Public API used by the daemon routers
# -----------------------------------------------------------------------------

async def run(req: ExecRequest) -> AsyncIterator[ExecEvent]:
    """Run `req.command`, yielding ExecEvents until completion.

    Steps:
      1. Resolve `cwd` under the trusted root.
      2. Check stored rules (auto-allow) → else request an approval.
      3. Spawn `asyncio.create_subprocess_shell`, stream stdout/stderr.
      4. Persist the run to `agent_execs`.
    """
    exec_id = uuid.uuid4().hex[:12]
    root = get_trusted_root()
    try:
        cwd = _resolve_under_root(req.cwd, root)
    except AgentSecurityError as e:
        yield ExecEvent("error", exec_id, {"error": str(e)})
        return

    # Approval gate.
    decision = check_rule(KIND_EXEC, req.to_dict())
    if not decision:
        if req.approval_id:
            a = get(req.approval_id)
            if not a or a.decision == "deny":
                yield ExecEvent("error", exec_id,
                                {"error": "approval denied or missing",
                                 "approval_id": req.approval_id})
                return
            decision = a.decision
        else:
            a = request(KIND_EXEC, req.to_dict())
            broadcast("approval/requested", {"approval": a.to_dict()})
            yield ExecEvent("pending_approval", exec_id,
                            {"approval_id": a.id, "command": req.command})
            # The caller (router) will re-issue the command once the user decides.
            return

    if decision != "allow":
        yield ExecEvent("error", exec_id, {"error": "denied by rule"})
        return

    # Spawn.
    try:
        proc = await asyncio.create_subprocess_shell(
            req.command,
            cwd=str(cwd),
            env={**os.environ, **req.env} if req.env else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except Exception as e:
        yield ExecEvent("error", exec_id, {"error": f"spawn failed: {e}"})
        return

    q: asyncio.Queue[ExecEvent] = asyncio.Queue()
    running = RunningExec(
        exec_id=exec_id, process=proc, started_at=time.time(),
        command=req.command, cwd=str(cwd),
        thread_id=req.thread_id, approval_id=req.approval_id, queue=q,
    )
    _running[exec_id] = running
    _persist_start(running, req)

    yield ExecEvent("started", exec_id, {
        "pid": proc.pid,
        "command": req.command,
        "cwd": str(cwd),
    })

    async def _pump(stream: asyncio.StreamReader, stream_name: str) -> None:
        while True:
            chunk = await stream.readline()
            if not chunk:
                return
            # Try UTF-8 first; on Windows, fall back to system code page
            # so emoji and Unicode characters in filenames don't garble output.
            try:
                text = chunk.decode("utf-8")
            except UnicodeDecodeError:
                text = chunk.decode(_SUBPROCESS_ENCODING, errors="replace")
            running.output_bytes += len(text.encode("utf-8"))
            ev = ExecEvent("chunk", exec_id,
                           {"stream": stream_name, "data": text})
            broadcast("exec/chunk", ev.to_dict())
            await q.put(ev)
            if running.output_bytes > MAX_OUTPUT_BYTES:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
                err = ExecEvent("error", exec_id, {"error": "output cap exceeded"})
                broadcast("exec/chunk", err.to_dict())
                await q.put(err)
                return

    pump_out = asyncio.create_task(_pump(proc.stdout, "stdout"))
    pump_err = asyncio.create_task(_pump(proc.stderr, "stderr"))

    try:
        exit_code = await asyncio.wait_for(proc.wait(), timeout=req.timeout_s)
    except asyncio.TimeoutError:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        await asyncio.gather(pump_out, pump_err, return_exceptions=True)
        ev = ExecEvent("error", exec_id,
                       {"error": f"timeout after {req.timeout_s}s", "exit": -1})
        broadcast("exec/done", ev.to_dict())
        await q.put(ev)
        _running.pop(exec_id, None)
        _persist_end(exec_id, exit_code=-1, status="killed")
        return

    await asyncio.gather(pump_out, pump_err, return_exceptions=True)
    ev = ExecEvent("done", exec_id, {"exit": exit_code})
    broadcast("exec/done", ev.to_dict())
    await q.put(ev)
    _running.pop(exec_id, None)
    _persist_end(exec_id, exit_code=exit_code, status="done")

    # Drain remaining events (if any) — yield them.
    while not q.empty():
        try:
            yield q.get_nowait()
        except asyncio.QueueEmpty:
            break


def kill(exec_id: str) -> bool:
    """Send SIGTERM to a running exec. Returns True if a signal was sent."""
    running = _running.get(exec_id)
    if not running:
        return False
    try:
        running.process.kill()
        return True
    except ProcessLookupError:
        return False


def list_running() -> list[dict]:
    return [
        {
            "exec_id": r.exec_id,
            "pid": r.process.pid,
            "command": r.command,
            "cwd": r.cwd,
            "started_at": r.started_at,
            "thread_id": r.thread_id,
            "approval_id": r.approval_id,
        }
        for r in _running.values()
    ]


# -----------------------------------------------------------------------------
# DB helpers
# -----------------------------------------------------------------------------

def _persist_start(running: "RunningExec", req: ExecRequest) -> None:
    from omni.agent.store import get_agent_store
    store = get_agent_store()
    with store._cur() as c:
        try:
            c.execute(
                "INSERT INTO agent_execs(pid, thread_id, command, cwd, started_at, approval_id, status) "
                "VALUES (?,?,?,?,?,?, 'running')",
                (running.process.pid, running.thread_id, req.command,
                 running.cwd, running.started_at, running.approval_id),
            )
        except Exception:
            pass


def _persist_end(exec_id: str, exit_code: int, status: str) -> None:
    from omni.agent.store import get_agent_store
    store = get_agent_store()
    running = _running.get(exec_id)
    pid = running.process.pid if running else None
    if pid is None:
        return
    with store._cur() as c:
        try:
            c.execute(
                "UPDATE agent_execs SET ended_at=?, exit_code=?, status=? WHERE pid=?",
                (time.time(), exit_code, status, pid),
            )
        except Exception:
            pass
