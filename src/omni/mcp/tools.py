"""MCP tool registry — the surface area OMNI exposes to peer runtimes.

Each tool has a JSON-Schema-like input + output. Tools are wired to the
underlying subsystems (crypto, robotics, jobs) with graceful disable if
optional deps are absent.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    handler: callable       # (input: dict) -> dict

    def manifest(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "outputSchema": self.output_schema,
        }


def _build_tools() -> list[Tool]:
    tools: list[Tool] = []

    # --- crypto -----------------------------------------------------------
    def _exploits_search(inp: dict) -> dict:
        from omni.tools.crypto.exploit_db import ExploitDB
        db = ExploitDB()
        items = db.search(root_cause=inp.get("root_cause"),
                          protocol=inp.get("protocol"),
                          chain=inp.get("chain"))
        return {"items": [e.to_dict() for e in items]}

    def _contract_analyze(inp: dict) -> dict:
        from omni.tools.crypto.contract_analyzer import analyze_contract
        return analyze_contract(inp["source"])

    def _defi_iloss(inp: dict) -> dict:
        from omni.tools.crypto.defi_analytics import iloss
        return {"ratio": inp["ratio"], "il_pct": iloss(inp["ratio"], numerical=True)}

    def _defi_tvl(inp: dict) -> dict:
        from omni.tools.crypto.tvl import decompose_tvl
        from omni.tools.crypto.defi_analytics import get_protocol as _gp
        return decompose_tvl(_gp(inp["protocol"]))

    def _token_safety(inp: dict) -> dict:
        from omni.tools.crypto.token_safety import score_token
        return score_token(inp["mint_info"])

    def _primitives_recommend(inp: dict) -> dict:
        from omni.tools.crypto.primitives import recommend
        return {"recommendations": [p.to_dict() for p in recommend(inp["task"])]}

    tools.extend([
        Tool("omni_crypto_exploit_search",
             "Search the DeFiHackLabs exploit catalog (root_cause/protocol/chain filters).",
             {"type": "object",
              "properties": {"root_cause": {"type": "string"},
                             "protocol":   {"type": "string"},
                             "chain":      {"type": "string"}},
              "required": []},
             {"type": "object", "properties": {"items": {"type": "array"}}},
             _exploits_search),
        Tool("omni_crypto_contract_analyze",
             "Static-analysis vulnerability scan of a Solidity contract.",
             {"type": "object",
              "properties": {"source": {"type": "string"}},
              "required": ["source"]},
             {"type": "object"},
             _contract_analyze),
        Tool("omni_crypto_defi_iloss",
             "Compute constant-product AMM impermanent loss for a price ratio.",
             {"type": "object",
              "properties": {"ratio": {"type": "number", "minimum": 0}},
              "required": ["ratio"]},
             {"type": "object"},
             _defi_iloss),
        Tool("omni_crypto_defi_tvl",
             "Decompose a protocol's TVL into DefiLlama's 5 standard buckets.",
             {"type": "object",
              "properties": {"protocol": {"type": "string"}},
              "required": ["protocol"]},
             {"type": "object"},
             _defi_tvl),
        Tool("omni_crypto_token_safety",
             "Score a Solana token on the 4 mint-authority safety checks.",
             {"type": "object",
              "properties": {"mint_info": {"type": "object"}},
              "required": ["mint_info"]},
             {"type": "object"},
             _token_safety),
        Tool("omni_crypto_primitives_recommend",
             "Recommend crypto primitives for a task ('password storage', 'post-quantum', etc.).",
             {"type": "object",
              "properties": {"task": {"type": "string"}},
              "required": ["task"]},
             {"type": "object"},
             _primitives_recommend),
    ])

    # --- robotics ---------------------------------------------------------
    def _robot_parse(inp: dict) -> dict:
        from omni.robotics.command_parser import CommandParser
        return CommandParser().parse(inp["text"]).model_dump()

    def _robot_run(inp: dict) -> dict:
        from omni.robotics.executor import run_mission
        return {"log": run_mission(inp["text"], sim=inp.get("sim", True))}

    def _robot_fk(inp: dict) -> dict:
        from omni.robotics.kinematics.math_lib import MathLib
        T = MathLib(inp["arm"]).fk(inp["joints"])
        return {"T": T.tolist()}

    def _robot_ik(inp: dict) -> dict:
        from omni.robotics.kinematics.math_lib import MathLib
        M = MathLib(inp["arm"])
        T_goal = M.translation_target(*inp["target"])
        sol, ok = M.ik(T_goal, thetalist0=inp.get("initial", [0.0, 0.0]))
        return {"joints": sol.tolist(), "success": ok}

    def _robot_plan(inp: dict) -> dict:
        from omni.robotics.planning.global_planner import plan
        path = plan(inp.get("algo", "astar"), tuple(inp["from"]), tuple(inp["to"]))
        return {"path": [list(p) for p in path], "steps": len(path)}

    tools.extend([
        Tool("omni_robot_parse",
             "Parse a natural-language command into a structured MissionPlan.",
             {"type": "object",
              "properties": {"text": {"type": "string"}},
              "required": ["text"]},
             {"type": "object"},
             _robot_parse),
        Tool("omni_robot_run",
             "Run a mission end-to-end (simulator or ROS, depending on OMNI_ROS).",
             {"type": "object",
              "properties": {"text": {"type": "string"},
                             "sim": {"type": "boolean", "default": True}},
              "required": ["text"]},
             {"type": "object"},
             _robot_run),
        Tool("omni_robot_fk",
             "Compute forward kinematics for an arm model.",
             {"type": "object",
              "properties": {"arm": {"type": "string"},
                             "joints": {"type": "array", "items": {"type": "number"}}},
              "required": ["arm", "joints"]},
             {"type": "object"},
             _robot_fk),
        Tool("omni_robot_ik",
             "Compute inverse kinematics for an arm model.",
             {"type": "object",
              "properties": {"arm": {"type": "string"},
                             "target": {"type": "array", "items": {"type": "number"},
                                        "description": "[x, y, z]"},
                             "initial": {"type": "array", "items": {"type": "number"}}},
              "required": ["arm", "target"]},
             {"type": "object"},
             _robot_ik),
        Tool("omni_robot_plan",
             "Plan a global path between two poses on a 2D occupancy grid.",
             {"type": "object",
              "properties": {"from": {"type": "array", "items": {"type": "number"}},
                             "to":   {"type": "array", "items": {"type": "number"}},
                             "algo": {"type": "string", "default": "astar"}},
              "required": ["from", "to"]},
             {"type": "object"},
             _robot_plan),
    ])

    # --- continuous work --------------------------------------------------
    def _jobs_create(inp: dict) -> dict:
        from omni.work.jobs import JobStore
        from omni.config import get_settings
        s = get_settings()
        store = JobStore(s.storage.db_path)
        j = store.create(name=inp["name"], task=inp["task"],
                         cron=inp.get("cron"), interval=inp.get("interval"),
                         params=inp.get("params") or {})
        return j.__dict__

    def _jobs_list(_inp: dict) -> dict:
        from omni.work.jobs import JobStore
        from omni.config import get_settings
        s = get_settings()
        store = JobStore(s.storage.db_path)
        return {"jobs": [j.__dict__ for j in store.list()]}

    def _jobs_cancel(inp: dict) -> dict:
        from omni.work.jobs import JobStore
        from omni.config import get_settings
        s = get_settings()
        store = JobStore(s.storage.db_path)
        return {"status": "canceled" if store.cancel(inp["id"]) else "not_found"}

    tools.extend([
        Tool("omni_jobs_create",
             "Create a continuous-work job (cron, interval, or one-shot).",
             {"type": "object",
              "properties": {"name": {"type": "string"},
                             "task": {"type": "string"},
                             "cron": {"type": "string"},
                             "interval": {"type": "integer"},
                             "params": {"type": "object"}},
              "required": ["name", "task"]},
             {"type": "object"},
             _jobs_create),
        Tool("omni_jobs_list",
             "List all scheduled jobs.",
             {"type": "object", "properties": {}, "required": []},
             {"type": "object"},
             _jobs_list),
        Tool("omni_jobs_cancel",
             "Cancel a scheduled job by id.",
             {"type": "object",
              "properties": {"id": {"type": "string"}},
              "required": ["id"]},
             {"type": "object"},
             _jobs_cancel),
    ])

    return tools


TOOLS: list[Tool] = _build_tools()
TOOL_BY_NAME: dict[str, Tool] = {t.name: t for t in TOOLS}
