# ROADMAP — OMNI-ASSISTANT v1.0

> Built off `MASTER_TEST_PLAN.md` (single source of truth). Each milestone
> is independently shippable + demonstrable.

---

## Week 1 — Foundation + Core Infra

| # | Deliverable | Status |
|---|-------------|--------|
| 1.1 | `MASTER_TEST_PLAN.md` v3 (Crypto + Electron + Robotics + OpenClaw) | ✅ |
| 1.2 | `pyproject.toml` + `requirements.txt` + `config/*.yaml` + `.env.example` | ✅ |
| 1.3 | `src/omni/{config,cli,__main__}` working; `python -m omni --help` lists 14 subcommands | ✅ |
| 1.4 | Provider router: `ProviderBase` + 9 live adapters + `MockProvider` | ✅ |
| 1.5 | `RateLimitManager` (token bucket + circuit breaker + health monitor) | ✅ |
| 1.6 | `omni chat`, `omni status`, `omni profile` work end-to-end in mock mode | ✅ |
| 1.7 | Hardware profiler + deployment mode selection | ✅ |
| 1.8 | Memory store: `SqliteStore` (FTS5) + `ContinuousLearning` (dual-write) | ✅ |
| 1.9 | `SearchOrchestrator.enhance_prompt()` — fan-out + dedup + rerank | ✅ |
| 1.10 | Crypto suite: `exploit_db`, `defi_analytics`, `tvl`, `contract_analyzer`, `token_safety`, `primitives` | ✅ |
| 1.11 | `omni scan`, `omni defi iloss`, `omni crypto exploits` work end-to-end | ✅ |
| 1.12 | **Demo milestone:** `omni chat "explain reentrancy"` returns the canned reentrancy answer in mock mode | ✅ |

## Week 2 — Robotics + Daemon + MCP

| # | Deliverable | Status |
|---|-------------|--------|
| 2.1 | Robotics: `command_parser` (NL→MissionPlan), `mission` (state machine), `world` (grid + A* + D* Lite) | ✅ |
| 2.2 | Robotics: `kinematics.math_lib` (FK/IK/Jacobian), `ekf` (localization) | ✅ |
| 2.3 | Robotics: `ros_bridge` (OMNI_ROS-gated) + `rdt_policy` (OMNI_RDT-gated) + `simulator` + `executor` | ✅ |
| 2.4 | `omni robot run "go to the kitchen and find the red cup" --sim` — full mission | ✅ |
| 2.5 | Continuous work: `celery_app`, `tasks.py`, `JobStore`, `scheduler`, `retry` | ✅ |
| 2.6 | `omni jobs create/list/cancel` | ✅ |
| 2.7 | Unified daemon: FastAPI + REST + WS + JSON-RPC (`/rpc`) | ✅ |
| 2.8 | MCP server: `omni mcp serve` — 15+ tools over stdio JSON-RPC | ✅ |
| 2.9 | OpenClaw descriptor exporter: `omni openclaw export` → `provider.json` + `memory.json` | ✅ |
| 2.10 | **Demo milestone:** end-to-end `go to the kitchen` mission with state transitions logged | ✅ |

## Month 1 — Web Frontend + Electron

| # | Deliverable | Status |
|---|-------------|--------|
| 3.1 | Vite + React 18 + TS scaffold, proxy to daemon | ✅ |
| 3.2 | 7 panes: Chat / Design / Code / Jobs / Robotics / Crypto / Settings | ✅ |
| 3.3 | WebSocket streaming chat (real `m.type=chat` chunks) | ✅ |
| 3.4 | Monaco editor (vanilla/React/Vue templates) with live iframe preview | ✅ |
| 3.5 | Fabric.js design canvas with AI palette generator | ✅ |
| 3.6 | Jobs panel (CRUD) + Robotics panel (parse/run/arm) | ✅ |
| 3.7 | Crypto panel (exploits/defi/audit/token/primitives) | ✅ |
| 3.8 | Electron shell: `main.ts` (BrowserWindow + daemon child process) | ✅ |
| 3.9 | Electron preload: `contextBridge` IPC (daemon, jsonrpc, notify, shell) | ✅ |
| 3.10 | Tray, native menu, single-instance, deep-links, electron-builder config | ✅ |
| 3.11 | **Demo milestone:** `cd electron && npm run electron:dev` → window opens, web UI loads, tray works | ✅ |

## Month 2-3 — Production + Polish

| # | Deliverable |
|---|-------------|
| 4.1 | Real icon assets for Electron tray + window |
| 4.2 | Daemon autostart on login (Windows registry / macOS LaunchAgent / systemd) |
| 4.3 | RDT-1B model swap-in (requires GPU + checkpoint) |
| 4.4 | Real ROS2 hardware integration (UR5 / ALOHA / TurtleBot) |
| 4.5 | Pyodide notebooks in the Data/ML pane |
| 4.6 | Plugin marketplace (creators sell tool wrappers, OMNI takes 20%) |
| 4.7 | Eval harness (SWE-bench / AgentBench for crypto/robotics benchmarks) |
| 4.8 | OpenClaw channel integration (route inbound messages through OMNI) |
| 4.9 | Per-tenant memory isolation + RBAC |
| 4.10 | Hosting tier: SAAS at $9.99/month with no-rate-limits |

---

## Stop conditions

Stop at any milestone that satisfies the user's needs. Every milestone is independently usable.
