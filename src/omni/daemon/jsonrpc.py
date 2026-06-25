"""JSON-RPC router (Codex app-server-protocol style).

Exposes the same methods over JSON-RPC 2.0 that the REST + WS endpoints
serve, so the Electron shell (and OpenClaw via MCP) can drive OMNI uniformly.

Methods (v0.1):
  initialize                        - returns protocolVersion + capabilities
  rpc.discover                      - returns list of available methods
  conversation/start                - returns {conversation_id}
  conversation/event subscription   - streamed events (token/tool_call/done)
  job/list · job/create · job/cancel · job/status
  robot/parse · robot/run
  crypto/exploits_search · crypto/contract_analyze
"""
from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from omni.config import get_settings
from omni.memory.store import ContinuousLearning
from omni.router.catalog import ProviderRegistry
from omni.ratelimit.manager import RateLimitManager
from omni.router.router import ModelRouter
from omni.work.jobs import JobStore

router = APIRouter()

PROTOCOL_VERSION = "0.1.0"
CAPABILITIES = {
    "chat": True,
    "streaming": True,
    "memory": True,
    "jobs": True,
    "robotics": True,
    "crypto": True,
    "multimodal_fusion": True,
    "openclaw_mcp_peer": True,
    "agent": True,
    "agent_fs": True,
    "agent_exec": True,
    "agent_threads": True,
    "agent_approvals": True,
    "agent_skills": True,
    "agent_modes": True,
    "agent_watcher": True,
}


@router.post("/rpc")
async def rpc_endpoint(request: Request) -> JSONResponse:
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"jsonrpc": "2.0", "error": {"code": -32700, "message": "parse error"}}, status_code=400)
    if body.get("jsonrpc") != "2.0":
        return JSONResponse({"jsonrpc": "2.0", "id": body.get("id"),
                            "error": {"code": -32600, "message": "invalid jsonrpc version"}}, status_code=200)
    method = body.get("method", "")
    params = body.get("params") or {}
    rid = body.get("id")
    try:
        result = await _dispatch(method, params, request)
    except _RpcError as e:
        return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": e.code, "message": e.message}}, status_code=200)
    except Exception as e:
        return JSONResponse({"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": str(e)}}, status_code=200)
    return JSONResponse({"jsonrpc": "2.0", "id": rid, "result": result})


class _RpcError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


async def _dispatch(method: str, params: dict, request: Request):
    if method == "initialize":
        return {"protocolVersion": PROTOCOL_VERSION, "capabilities": CAPABILITIES,
                "server": {"name": "omni-assistant", "version": "0.1.0"}}
    if method == "rpc.discover":
        return {"methods": [
            "initialize", "rpc.discover",
            "conversation/start",
            "job/list", "job/create", "job/cancel", "job/status",
            "robot/parse", "robot/run",
            "crypto/exploits_search", "crypto/contract_analyze",
            # Agent runtime (Codex-style chat + VSCode-style code)
            "agent/fs_list", "agent/fs_read", "agent/fs_write",
            "agent/fs_apply_patch", "agent/fs_search", "agent/fs_fuzzy",
            "agent/exec", "agent/exec_kill", "agent/exec_list",
            "agent/approval_request", "agent/approval_decide",
            "agent/approval_list_pending", "agent/approval_list_rules",
            "agent/thread_start", "agent/thread_list", "agent/thread_get",
            "agent/thread_rename", "agent/thread_set_mode",
            "agent/thread_archive", "agent/thread_delete", "agent/thread_fork",
            "agent/thread_messages", "agent/thread_append_message",
            "agent/skill_list", "agent/skill_get", "agent/skill_install",
            "agent/mode_list", "agent/watcher_start", "agent/watcher_stop",
            "agent/status",
        ]}
    if method == "conversation/start":
        # Sprint 1.10: keep the full message history; only the last user turn
        # gets the <memory>...</memory> block. Previously the whole list was
        # replaced with a single augmented user message, which broke the
        # multi-turn context window that providers need.
        messages = list(params.get("messages") or [])
        task_label = params.get("task_label", "general")
        use_memory = bool(params.get("use_memory", True))
        s = get_settings()
        cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
        if use_memory and messages:
            so = SearchOrchestrator(cl)
            last_idx = max(
                (i for i, m in enumerate(messages) if m.get("role") == "user"),
                default=-1,
            )
            if last_idx >= 0:
                last_user = messages[last_idx]
                messages[last_idx] = {**last_user,
                                      "content": so.enhance_prompt(last_user.get("content", ""))}
        registry = ProviderRegistry.load()
        rm = RateLimitManager(registry)
        r = ModelRouter(registry, rm)
        c = r.chat(messages, task_label=task_label)
        # Persist to memory and surface the stable id as conversation_id.
        last_user_text = messages[last_idx].get("content", "") if last_idx >= 0 else ""
        obs = cl.learn_from_interaction(last_user_text, c.text, c.provider, "none", task_type=task_label)
        return {"conversation_id": (obs.content_hash if obs else uuid.uuid4().hex[:12]),
                "message_id": (obs.content_hash if obs else ""),
                "text": c.text, "provider": c.provider, "model": c.model,
                "tokens_in": c.tokens_in, "tokens_out": c.tokens_out}
    if method == "job/list":
        s = get_settings()
        store = JobStore(s.storage.db_path)
        return {"jobs": [j.__dict__ for j in store.list()]}
    if method == "job/create":
        s = get_settings()
        store = JobStore(s.storage.db_path)
        j = store.create(name=params["name"], task=params["task"],
                         cron=params.get("cron"), interval=params.get("interval"),
                         params=params.get("params") or {})
        return j.__dict__
    if method == "job/cancel":
        s = get_settings()
        store = JobStore(s.storage.db_path)
        return {"status": "canceled" if store.cancel(params["id"]) else "not_found"}
    if method == "job/status":
        s = get_settings()
        store = JobStore(s.storage.db_path)
        j = store.get(params["id"])
        if not j:
            raise _RpcError(-32602, f"job not found: {params['id']}")
        return j.__dict__
    if method == "robot/parse":
        from omni.robotics.command_parser import CommandParser
        return CommandParser().parse(params["text"]).model_dump()
    if method == "robot/run":
        from omni.robotics.executor import run_mission
        return {"log": run_mission(params["text"], sim=params.get("sim", True))}
    # Sprint 1.7: real-kinematics RPC methods (no LLM round-trip).
    if method == "robot/fk":
        from omni.robotics.kinematics.math_lib import MathLib
        arm = params.get("arm", "two_link")
        joints = list(params.get("joints", []))
        T = MathLib(arm).fk(joints)
        return {"arm": arm, "joints": joints, "T": T.tolist()}
    if method == "robot/ik":
        from omni.robotics.kinematics.math_lib import MathLib
        arm = params.get("arm", "two_link")
        target = list(params.get("target", []))
        init = list(params.get("initial", [0.1] * 2))
        M = MathLib(arm)
        T_goal = M.translation_target(*target)
        sol, ok = M.ik(T_goal, thetalist0=init)
        return {"arm": arm, "target": target, "joints": sol.tolist(), "success": bool(ok)}
    if method == "robot/plan":
        from omni.robotics.world import World, plan_path
        frm = tuple(params.get("from", []))
        to  = tuple(params.get("to", []))
        algo = params.get("algo", "astar")
        path = plan_path(algo, frm, to, World.kitchen_layout())
        return {"from": list(frm), "to": list(to), "algo": algo,
                "path": [list(p) for p in path], "steps": len(path)}
    if method == "crypto/exploits_search":
        from omni.tools.crypto.exploit_db import ExploitDB
        db = ExploitDB()
        items = db.search(root_cause=params.get("root_cause"),
                          protocol=params.get("protocol"),
                          chain=params.get("chain"))
        return {"items": [e.to_dict() for e in items]}
    if method == "crypto/contract_analyze":
        from omni.tools.crypto.contract_analyzer import analyze_contract
        return analyze_contract(params["source"])
    # Sprint 1.8: real crypto math RPC methods (no LLM round-trip).
    if method == "crypto/defi_iloss":
        from omni.tools.crypto.defi_analytics import iloss as _il
        ratio = float(params.get("ratio", 1.0))
        return {"ratio": ratio, "il_pct": _il(ratio, numerical=True)}
    if method == "crypto/defi_tvl":
        from omni.tools.crypto.tvl import decompose_tvl
        from omni.tools.crypto.defi_analytics import get_protocol as _gp
        return decompose_tvl(_gp(params.get("protocol", "")))
    if method == "crypto/token_safety":
        from omni.tools.crypto.token_safety import score_token
        return score_token(dict(params.get("mint_info") or {}))
    if method == "crypto/primitives_recommend":
        from omni.tools.crypto.primitives import recommend
        return {"recommendations": [p.to_dict() for p in recommend(params.get("task", ""))]}
    # ---- Agent runtime: filesystem ----------------------------------------
    if method == "agent/fs_list":
        from omni.agent import fs_ops
        tree = fs_ops.list_tree(
            params.get("root"), int(params.get("max_depth", 4)),
            bool(params.get("include_hidden", False)),
        )
        return tree.to_dict()
    if method == "agent/fs_read":
        from omni.agent import fs_ops
        return fs_ops.read_file(params["path"])
    if method == "agent/fs_write":
        from omni.agent import fs_ops
        return fs_ops.write_file(
            params["path"], params["content"],
            bool(params.get("create_dirs", True)),
        )
    if method == "agent/fs_apply_patch":
        from omni.agent import fs_ops
        return fs_ops.apply_patch(params["path"], params["unified_diff"])
    if method == "agent/fs_search":
        from omni.agent import fs_ops
        hits = fs_ops.search_text(
            params.get("query", ""), params.get("root"),
            params.get("glob"), bool(params.get("regex", False)),
            int(params.get("ctx", 2)), int(params.get("max_hits", 200)),
        )
        return {"hits": hits, "count": len(hits)}
    if method == "agent/fs_fuzzy":
        from omni.agent import fs_ops
        paths = fs_ops.list_flat(params.get("root"), max_depth=6)
        matches = fs_ops.fuzzy_match(
            params.get("query", ""), paths,
            int(params.get("k", 20)),
        )
        return {"matches": matches, "total_paths": len(paths)}
    # ---- Agent runtime: exec + approvals ---------------------------------
    if method == "agent/exec":
        from omni.agent import exec_ops as _eo
        er = _eo.ExecRequest(
            command=params["command"], cwd=params.get("cwd", "."),
            timeout_s=int(params.get("timeout_s", 120)),
            env=dict(params.get("env") or {}),
            approval_id=params.get("approval_id"),
            thread_id=params.get("thread_id"),
        )
        events: list[dict] = []
        async for ev in _eo.run(er):
            events.append(ev.to_dict())
            if ev.kind == "pending_approval":
                return {"status": "pending_approval",
                        "approval_id": ev.data.get("approval_id"),
                        "events": events}
        return {"status": "ok", "events": events}
    if method == "agent/exec_kill":
        from omni.agent import exec_ops as _eo
        return {"killed": _eo.kill(params["exec_id"])}
    if method == "agent/exec_list":
        from omni.agent import exec_ops as _eo
        return {"running": _eo.list_running()}
    if method == "agent/approval_request":
        from omni.agent import approvals as ap
        a = ap.request(params["kind"], dict(params.get("payload") or {}))
        ap.broadcast("approval/requested", {"approval": a.to_dict()})
        return a.to_dict()
    if method == "agent/approval_decide":
        from omni.agent import approvals as ap
        a = ap.decide(
            params["approval_id"], bool(params.get("allow", True)),
            params.get("decided_by", "user"), params.get("reason"),
            bool(params.get("remember", False)),
        )
        if a is None:
            raise _RpcError(-32602, "approval not found or already decided")
        ap.broadcast("approval/resolved", {"approval": a.to_dict()})
        return a.to_dict()
    if method == "agent/approval_list_pending":
        from omni.agent import approvals as ap
        rows = ap.list_pending(params.get("kind"))
        return {"pending": [a.to_dict() for a in rows]}
    if method == "agent/approval_list_rules":
        from omni.agent import approvals as ap
        return {"rules": ap.list_rules()}
    # ---- Agent runtime: threads + messages -------------------------------
    if method == "agent/thread_start":
        from omni.agent import sessions as sm
        t = sm.create(
            params.get("name", "New thread"), params.get("cwd", "."),
            params.get("mode", "default"), params.get("model"),
            params.get("parent_id"),
        )
        return t.to_dict()
    if method == "agent/thread_list":
        from omni.agent import sessions as sm
        return {"threads": [t.to_dict() for t in sm.list_all(
            bool(params.get("include_archived", False)),
            int(params.get("limit", 200)),
        )]}
    if method == "agent/thread_get":
        from omni.agent import sessions as sm
        t = sm.get(params["id"])
        if not t:
            raise _RpcError(-32602, f"thread not found: {params['id']}")
        return t.to_dict()
    if method == "agent/thread_rename":
        from omni.agent import sessions as sm
        if not sm.rename(params["id"], params["name"]):
            raise _RpcError(-32602, "thread not found")
        return sm.get(params["id"]).to_dict()
    if method == "agent/thread_set_mode":
        from omni.agent import sessions as sm
        from omni.agent import modes as mm
        if params["mode"] not in mm.MODES:
            raise _RpcError(-32602, f"unknown mode: {params['mode']}")
        if not sm.set_mode(params["id"], params["mode"]):
            raise _RpcError(-32602, "thread not found")
        return sm.get(params["id"]).to_dict()
    if method == "agent/thread_archive":
        from omni.agent import sessions as sm
        if not sm.archive(params["id"], bool(params.get("archived", True))):
            raise _RpcError(-32602, "thread not found")
        return sm.get(params["id"]).to_dict()
    if method == "agent/thread_delete":
        from omni.agent import sessions as sm
        if not sm.delete(params["id"]):
            raise _RpcError(-32602, "thread not found")
        return {"deleted": params["id"]}
    if method == "agent/thread_fork":
        from omni.agent import sessions as sm
        t = sm.fork(params["id"], params.get("name"))
        if not t:
            raise _RpcError(-32602, "parent thread not found")
        return t.to_dict()
    if method == "agent/thread_messages":
        from omni.agent import sessions as sm
        return {"messages": [m.to_dict() for m in sm.list_messages(
            params["id"], int(params.get("limit", 1000)),
        )]}
    if method == "agent/thread_append_message":
        from omni.agent import sessions as sm
        if not sm.get(params["thread_id"]):
            raise _RpcError(-32602, "thread not found")
        m = sm.append(
            params["thread_id"], params["role"], params["content"],
            params.get("tool_name"), params.get("tool_payload"),
            params.get("provider"), params.get("tokens_in"),
            params.get("tokens_out"), params.get("message_id"),
        )
        return m.to_dict()
    # ---- Agent runtime: skills / modes / watcher ------------------------
    if method == "agent/skill_list":
        from omni.agent import skills as sk
        return {"skills": [s.to_dict() for s in sk.list_skills()]}
    if method == "agent/skill_get":
        from omni.agent import skills as sk
        s = sk.get(params["name"])
        if not s:
            raise _RpcError(-32602, "skill not found")
        return s.to_dict()
    if method == "agent/skill_install":
        from omni.agent import skills as sk
        s = sk.register_user_skill(params["path"])
        if not s:
            raise _RpcError(-32602, "could not read skill file")
        return s.to_dict()
    if method == "agent/mode_list":
        from omni.agent import modes as mm
        return {"modes": [m.__dict__ for m in mm.list_modes()]}
    if method == "agent/watcher_start":
        from omni.agent import watcher
        ok = watcher.start(params["thread_id"])
        return {"started": ok, **watcher.status()}
    if method == "agent/watcher_stop":
        from omni.agent import watcher
        watcher.stop()
        return {"stopped": True, **watcher.status()}
    if method == "agent/status":
        from omni.agent import sessions as sm
        from omni.agent import exec_ops as eo
        from omni.agent import fs_ops
        from omni.agent import watcher
        return {
            **sm.stats(),
            "running_execs": len(eo.list_running()),
            **watcher.status(),
            "trusted_root": str(fs_ops.get_trusted_root()),
        }
    raise _RpcError(-32601, f"method not found: {method}")
