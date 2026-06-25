"""REST endpoints: /v1/chat, /v1/chat/stream, /feedback, /health, /jobs/*."""
from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from omni.config import get_settings
from omni.router.catalog import ProviderRegistry
from omni.ratelimit.manager import RateLimitManager
from omni.router.router import ModelRouter
from omni.memory.store import ContinuousLearning
from omni.memory.search import SearchOrchestrator
from omni.work.jobs import JobStore

router = APIRouter()


# --- Schemas ---------------------------------------------------------------

class ChatRequest(BaseModel):
    messages: list[dict]
    task_label: str = "general"
    task_complexity: str = "low"
    modality: str = "text"
    urgency: str = "normal"
    use_memory: bool = True


class FeedbackRequest(BaseModel):
    message_id: str
    positive: bool
    comment: str | None = None


# --- Helpers ---------------------------------------------------------------

def _router() -> ModelRouter:
    registry = ProviderRegistry.load()
    rm = RateLimitManager(registry)
    return ModelRouter(registry, rm)


def _memory() -> ContinuousLearning:
    s = get_settings()
    return ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)


# --- Endpoints -------------------------------------------------------------

@router.post("/v1/chat")
def v1_chat(req: ChatRequest) -> dict:
    r = _router()
    messages = list(req.messages)  # don't mutate the caller's list
    if req.use_memory and messages:
        so = SearchOrchestrator(_memory())
        # Sprint 1.10: keep the full conversation history verbatim; only the
        # *last* user turn gets the <memory>...</memory> block prepended.
        # Previously we replaced the entire message list with a single
        # augmented user message, which destroyed the dialogue context that
        # providers (and humans) rely on for multi-turn chats.
        last_idx = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"),
            default=-1,
        )
        if last_idx >= 0:
            last_user = messages[last_idx]
            enhanced = so.enhance_prompt(last_user.get("content", ""))
            messages = list(messages)
            messages[last_idx] = {**last_user, "content": enhanced}
    c = r.chat(messages, task_label=req.task_label,
               task_complexity=req.task_complexity, modality=req.modality, urgency=req.urgency)
    # Store in memory (best-effort) and surface the stable id as message_id so
    # subsequent POST /feedback can update the same observation.
    message_id = ""
    if req.use_memory and messages:
        cl = _memory()
        last_user_text = messages[last_idx].get("content", "") if req.use_memory and last_idx >= 0 else ""
        obs = cl.learn_from_interaction(last_user_text, c.text, c.provider, "none", task_type=req.task_label)
        if obs:
            message_id = obs.content_hash
    return {
        "text": c.text,
        "provider": c.provider,
        "model": c.model,
        "tokens_in": c.tokens_in,
        "tokens_out": c.tokens_out,
        "latency_ms": c.latency_ms,
        "routing_decision": c.routing_decision,
        "message_id": message_id,
    }


@router.post("/v1/chat/stream")
def v1_chat_stream(req: ChatRequest) -> StreamingResponse:
    r = _router()
    provider = r.route_request(task_complexity=req.task_complexity, modality=req.modality, urgency=req.urgency)

    def _gen():
        for chunk in provider.stream(req.messages):
            yield f"data: {json.dumps({'chunk': chunk, 'provider': provider.name})}\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(_gen(), media_type="text/event-stream")


@router.post("/feedback")
def feedback(req: FeedbackRequest) -> dict:
    s = get_settings()
    cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
    fb = "positive" if req.positive else "negative"
    ok = cl.update_feedback(req.message_id, fb)
    return {"status": "learned" if ok else "not_found", "observation_id": req.message_id if ok else None}


@router.get("/health")
def health() -> dict:
    s = get_settings()
    registry = ProviderRegistry.load()
    rm = RateLimitManager(registry)
    out = {
        "service": "omni-assistant",
        "version": "0.1.0",
        "flags": {"live": s.flags.live, "ros": s.flags.ros, "rdt": s.flags.rdt},
        "providers": [],
    }
    for p_meta in registry.all():
        b = rm.bucket(p_meta.key)
        cb = rm.breaker(p_meta.key)
        out["providers"].append({
            "name": p_meta.display_name,
            "key": p_meta.key,
            "configured": p_meta.is_configured(),
            "available": round(b.available(), 2) if b else 0,
            "capacity": b.capacity if b else 0,
            "breaker": cb.state if cb else "?",
        })
    return out


# --- Jobs ------------------------------------------------------------------

@router.get("/jobs")
def jobs_list() -> dict:
    s = get_settings()
    store = JobStore(s.storage.db_path)
    return {"jobs": [j.__dict__ for j in store.list()]}


class JobCreate(BaseModel):
    name: str
    task: str
    cron: str | None = None
    interval: int | None = None
    params: dict = Field(default_factory=dict)


@router.post("/jobs")
def jobs_create(req: JobCreate) -> dict:
    s = get_settings()
    store = JobStore(s.storage.db_path)
    j = store.create(name=req.name, task=req.task, cron=req.cron, interval=req.interval, params=req.params)
    return j.__dict__


@router.delete("/jobs/{job_id}")
def jobs_cancel(job_id: str) -> dict:
    s = get_settings()
    store = JobStore(s.storage.db_path)
    ok = store.cancel(job_id)
    return {"status": "canceled" if ok else "not_found"}


@router.get("/jobs/{job_id}")
def jobs_get(job_id: str) -> dict:
    s = get_settings()
    store = JobStore(s.storage.db_path)
    j = store.get(job_id)
    if not j:
        raise HTTPException(404, "job not found")
    return j.__dict__


# --- Robotics --------------------------------------------------------------

class RobotParseRequest(BaseModel):
    text: str

@router.post("/robot/parse")
def robot_parse(req: RobotParseRequest) -> dict:
    from omni.robotics.command_parser import CommandParser
    return CommandParser().parse(req.text).model_dump()


class RobotRunRequest(BaseModel):
    text: str
    sim: bool = True

@router.post("/robot/run")
def robot_run(req: RobotRunRequest) -> dict:
    from omni.robotics.executor import run_mission
    return {"log": run_mission(req.text, sim=req.sim)}


# --- Robotics (real kinematics — Sprint 1.7) -----------------------------

class RobotFkRequest(BaseModel):
    arm: str = "two_link"
    joints: list[float] = Field(default_factory=list)


class RobotIkRequest(BaseModel):
    arm: str = "two_link"
    target: list[float]
    initial: list[float] | None = None


class RobotPlanRequest(BaseModel):
    # `frm` collides with Pydantic v2's `from_` reserved word; use the alias
    # `from` so the JSON body uses `from`/`to`, but the Python attribute
    # remains `frm`.
    frm: list[float] = Field(alias="from")
    to: list[float]
    algo: str = "astar"

    class Config:
        populate_by_name = True


@router.post("/robot/fk")
def robot_fk(req: RobotFkRequest) -> dict:
    """Forward kinematics for an arm model. Real call into MathLib (no LLM)."""
    from omni.robotics.kinematics.math_lib import MathLib
    M = MathLib(req.arm)
    T = M.fk(req.joints)
    return {"arm": req.arm, "joints": req.joints, "T": T.tolist()}


@router.post("/robot/ik")
def robot_ik(req: RobotIkRequest) -> dict:
    """Inverse kinematics for an arm model. Real call into MathLib."""
    from omni.robotics.kinematics.math_lib import MathLib
    M = MathLib(req.arm)
    T_goal = M.translation_target(*req.target)
    init = req.initial if req.initial is not None else [0.1] * 2
    sol, ok = M.ik(T_goal, thetalist0=init)
    return {"arm": req.arm, "target": req.target, "joints": sol.tolist(), "success": bool(ok)}


@router.post("/robot/plan")
def robot_plan(req: RobotPlanRequest) -> dict:
    """Global path planning on the kitchen-layout grid. Real call into world.py."""
    from omni.robotics.world import World, plan_path
    world = World.kitchen_layout()
    path = plan_path(req.algo, tuple(req.frm), tuple(req.to), world)
    return {"from": req.frm, "to": req.to, "algo": req.algo,
            "path": [list(p) for p in path], "steps": len(path)}


# --- Crypto ----------------------------------------------------------------

class CryptoSearchRequest(BaseModel):
    root_cause: str | None = None
    protocol: str | None = None
    chain: str | None = None

@router.get("/crypto/exploits")
def crypto_exploits(root_cause: str | None = None,
                    protocol: str | None = None,
                    chain: str | None = None) -> dict:
    from omni.tools.crypto.exploit_db import ExploitDB
    db = ExploitDB()
    return {"items": [e.to_dict() for e in db.search(root_cause, protocol, chain)]}


class ContractScanRequest(BaseModel):
    source: str

@router.post("/crypto/scan")
def crypto_scan(req: ContractScanRequest) -> dict:
    from omni.tools.crypto.contract_analyzer import analyze_contract
    return analyze_contract(req.source)


# --- Crypto math (Sprint 1.8 — no LLM round-trip) -------------------------

@router.get("/crypto/defi/iloss")
def crypto_defi_iloss(ratio: float) -> dict:
    """Impermanent loss at a constant-product price ratio."""
    from omni.tools.crypto.defi_analytics import iloss as _il
    return {"ratio": ratio, "il_pct": _il(ratio, numerical=True)}


@router.get("/crypto/defi/tvl")
def crypto_defi_tvl(protocol: str) -> dict:
    """DefiLlama-style TVL bucket decomposition for `protocol`."""
    from omni.tools.crypto.tvl import decompose_tvl
    from omni.tools.crypto.defi_analytics import get_protocol as _gp
    return decompose_tvl(_gp(protocol))


class TokenSafetyRequest(BaseModel):
    mint_info: dict


@router.post("/crypto/token-safety")
def crypto_token_safety(req: TokenSafetyRequest) -> dict:
    """Score a Solana token on the 4 mint-authority safety checks."""
    from omni.tools.crypto.token_safety import score_token
    return score_token(req.mint_info)


@router.get("/crypto/primitives")
def crypto_primitives(task: str) -> dict:
    """Recommend crypto primitives for `task` (no LLM)."""
    from omni.tools.crypto.primitives import recommend
    return {"recommendations": [p.to_dict() for p in recommend(task)]}
