# OMNI-ASSISTANT v1.0 — MASTER TEST PLAN (v3 — +OPENCLAW)

> **Single source of truth.** Every feature, every UI screen, every acceptance criterion.
> Any AI model or developer continuing this work MUST read this file before writing code.
> Status of every checkbox is the project's ground truth.
>
> **v3 changelog (2026-06-20):** Added OpenClaw as a *complementary peer runtime* — OMNI
> surfaces its crypto/security/robotics tools via an MCP server that OpenClaw can
> consume; OMNI mirrors OpenClaw's `openclaw.plugin.json` descriptor format for
> providers + memory. See §0 decision 8 and §4.37–4.38.
>
> **v2 changelog (2026-06-20):** Added Electron desktop app, Continuous-Work scheduler
> (Celery+Redis), and Robotics Control Center (PythonRobotics + ModernRobotics + ROS2 +
> RDT-1B). Unified daemon now serves JSON-RPC (Electron) + REST/WS (web/CLI). See §0
> decisions 4–6 and §4.19–4.36.

---

## 0. HOW TO USE THIS FILE

### If you are a new AI / developer picking up this project

1. Read **§1** (one-paragraph project summary) → know what we're building.
2. Read **§2** (glossary) → speak the same vocabulary.
3. Read **§3** (architecture map) → know where every file lives and its status.
4. Read **§8** (handoff guide) → the anti-drift rules you must follow.
5. Find your assigned feature in **§4** → read its full spec block before touching code.
6. After writing code → run **§4.x.g** (test commands) → update **§4.x.h** status + **§9** progress log.

### Status legend

| Symbol | Meaning |
|--------|---------|
| `[ ]` | Not started |
| `[~]` | In progress |
| `[x]` | Done & verified |
| `[!]` | Blocked / needs decision |

### Where the project lives

- **This file:** `omni-assistant/MASTER_TEST_PLAN.md`
- **Code root:** `omni-assistant/` (Python `src/omni/` + `frontend/` + `electron/`)
- **Configs:** `omni-assistant/config/`
- **Research corpus:** `../research/` (35 files) + sibling repos (`../codex-main`, `../PythonRobotics-master`, `../ModernRobotics-master`, `../awesome-robotics-master`, `../RoboticsDiffusionTransformer-main`) — analyzed in `docs/RESEARCH_ANALYSIS.md`

### The locked decisions (do not re-litigate)

1. **Domain tool** = Crypto & Security Wizard (full suite)
2. **Router** = Mock-by-default; live provider calls only when `OMNI_LIVE=1` + keys present
3. **Web frontend** = React/Vite + WebRTC (Chat / Design / Code / Jobs / Robotics / Crypto panes)
4. **Daemon** = ONE unified `omni daemon` serving JSON-RPC (Electron) + REST/WS (web + CLI) — Codex-pattern
5. **Electron** = Wraps the web UI (loads Vite/React into BrowserWindow) + native shell (tray, menus, notifications, single-instance, autostart)
6. **Continuous work** = Celery + Redis (distributed, persistent across restarts; tasks can run days/months)
7. **Robotics** = Full depth: PythonRobotics navigation + ModernRobotics math + ROS2 bridge + RDT-1B manipulation (ROS bridge and RDT **feature-flagged OFF** by default — `OMNI_ROS`/`OMNI_RDT` gates; need GPU/checkpoint/ROS install when on)
8. **OpenClaw integration** = OMNI surfaces crypto/security/robotics tools via an **MCP server** (Python) that OpenClaw consumes as a peer runtime; OMNI mirrors OpenClaw's `openclaw.plugin.json` descriptor format for providers + memory. Do NOT duplicate OpenClaw's channel system, Control UI, or in-process cron.

---

## 1. PROJECT IN ONE PARAGRAPH

**OMNI-ASSISTANT** is a zero-capital, multi-modal, multi-provider AI assistant framework. It routes requests across free-tier LLM providers (NVIDIA NIM, Groq, Together, Fireworks, Google AI, OpenRouter, Hugging Face, Replicate, Cloudflare) based on **capability not brand**, enforces per-provider rate limits via token-bucket + circuit-breaker, learns continuously via dual-write (SQLite+FTS5 + ChromaDB) memory, runs **long-lived/distributed work** via Celery+Redis with cron scheduling (tasks can run for days/months, resume across restarts), ships a fully-realized Crypto & Security Wizard grounded in the research corpus, and a Robotics Control Center spanning classical navigation (A*/D* Lite/DWA), Modern-Robotics kinematics/dynamics, optional ROS2 hardware bridges, and an optional RDT-1B diffusion manipulation policy. Delivered as a **unified JSON-RPC + REST/WS daemon** with a React/Vite web frontend AND an Electron desktop shell that wraps the web UI with native tray/menus/notifications. Hardware-adaptive deployment runs anywhere.

---

## 2. GLOSSARY

| Term | Definition |
|------|-----------|
| **Provider** | An LLM inference backend (NIM, Groq, etc.) implementing `ProviderBase`. |
| **Router** | `ModelRouter` — picks the best provider per request using capability + rate + health. |
| **Token Bucket** | Rate-limit primitive: tokens refill at `rate/min`, requests consume tokens. |
| **Circuit Breaker** | Pauses a failing provider (open) → probes (half-open) → resumes (closed). |
| **Fallback Chain** | Ordered provider list: primary fails → secondary → tertiary (9router 3-tier pattern). |
| **Translator** | Normalizes request/response between OpenAI / Anthropic / Gemini formats. |
| **RAG** | Retrieval-Augmented Generation — inject past context into prompts. |
| **FTS5** | SQLite full-text search v5 — lexical recall over the memory store. |
| **Dual-Write** | Every memory written to BOTH SQLite (relational+FTS5) and ChromaDB (vector). |
| **Curator** | Decides what to persist vs discard (hermes-agent pattern). |
| **Progressive Disclosure** | 3-tier search: summary (50tok) → timeline → detail (500tok); ~10x token savings. |
| **Search Orchestrator** | Fans out query to FTS5 + vector → dedupes (SHA256) → reranks. |
| **Modality Fusion** | Combines text/voice/vision/video embeddings → picks dominant modality. |
| **TVL** | Total Value Locked — DeFi metric. DefiLlama buckets: tvl/staking/pool2/borrowed/ownTokens. |
| **IL** | Impermanent Loss — LP position value divergence vs holding. |
| **Token-Safety Checklist** | 4 mint-authority checks: MUTABLE / BURNED / FROZEN / RENOUNCED. |
| **Deployment Mode** | cloud_only / hybrid / local_first / fully_local — chosen by HardwareProfiler. |
| **Mock Provider** | Deterministic provider returning canned responses; default when no keys set. |
| **OMNI_LIVE** | Env flag (`0`/`1`). When `1`, provider adapters make real HTTP calls. |
| **Daemon** | ONE persistent `omni daemon` process exposing JSON-RPC (Electron) + REST/WS (web/CLI). |
| **App-server protocol** | JSON-RPC method set modeled on Codex `app-server-protocol` (initialize/conversation/approval/...). |
| **Celery task** | A unit of asynchronous/distributed work executed by a Celery worker. |
| **Celery beat** | Celery's scheduler — reads `beat_schedule` (cron/interval/date triggers). |
| **Job** | A user-scheduled continuous-work item (cron expr + task + params) persisted in DB. |
| **FK / IK** | Forward / Inverse Kinematics — map joint angles ↔ end-effector pose. |
| **DWA** | Dynamic Window Approach — local reactive planner producing (v, ω). |
| **Mission state machine** | High-level task orchestration (idle → navigating → arriving → manipulating). |
| **RDT-1B** | Robotics Diffusion Transformer — 1B-param policy predicting 64-step action chunks from language+vision+proprioception. Feature-flagged (`OMNI_RDT`). |
| **ROS2 bridge** | Optional adapter publishing/subscribing ROS2 topics (Twist, Odometry, LaserScan). Gate: `OMNI_ROS`. |
| **Electron main / preload / renderer** | Electron's 3-process model: main (Node/native), preload (sandboxed bridge), renderer (web UI). |
| **IPC** | Inter-Process Communication — Electron's `ipcMain`/`ipcRenderer`/`contextBridge`. |
| **MCP server** | Model Context Protocol — JSON-RPC over stdio/HTTP exposing tools/resources to MCP clients (e.g. OpenClaw, Claude Code, etc.). |
| **MCP client** | An MCP consumer (OpenClaw, an LLM agent) that calls MCP servers for tools. |
| **Peer runtime** | OpenClaw is a peer runtime to OMNI: each is a long-lived process; they talk over MCP, not by linking code. |
| **Plugin descriptor** | `openclaw.plugin.json` manifest pattern: `id` / `kind` / `activation` / `modelSupport` / `modelCatalog` / `setup` / `contracts`. OMNI mirrors this for provider+memory compatibility. |
| **OMNI_ROS** | Env flag. When `1`, ROS2 bridge enabled (requires ROS install). |
| **OMNI_RDT** | Env flag. When `1`, RDT manipulation policy enabled (requires GPU + 1B checkpoint). |

---

## 3. ARCHITECTURE MAP

> Every file. Status tracked here is ground truth.

```
omni-assistant/
├── MASTER_TEST_PLAN.md            [x] THIS FILE
├── README.md                      [ ] setup, run, architecture overview
├── requirements.txt               [ ] pinned deps, heavy ones optional
├── pyproject.toml                 [ ] package metadata (src layout)
├── .env.example                   [ ] all 9 provider keys + OMNI_LIVE + DB paths
│
├── config/
│   ├── providers.yaml             [ ] provider catalog: caps, rate-limits, modalities
│   ├── routing_matrix.yaml        [ ] task→(primary,fallback) mapping
│   ├── jobs.yaml                  [ ] default Celery beat schedule (cron/interval)
│   └── robotics.yaml              [ ] robot model defaults (Mlist/Glist/Slist), RDT cfg
│
├── docs/
│   ├── RESEARCH_ANALYSIS.md       [ ] 40-file inventory (35 research + 5 sibling repos)
│   ├── ROADMAP.md                 [ ] Week 1 / Week 2 / Month 1 / Month 2-3
│   ├── ETHICS.md                  [ ] crypto + robotics + AI responsible-use
│   └── REVENUE_NOTES.md           [ ] §6 business plan + risk flags (no code)
│
├── data/
│   ├── defi_exploits.json         [ ] DeFiHackLabs schema + ~20 seeded entries
│   └── robots/                    [ ] example robot models (UR5, 2-link arm)
│
├── frontend/                      # React/Vite web UI (also loaded by Electron)
│   ├── package.json               [ ]
│   ├── vite.config.ts             [ ]
│   ├── index.html                 [ ]
│   └── src/
│       ├── main.tsx               [ ] React 18 entry
│       ├── App.tsx                [ ] layout, modality switcher
│       ├── ws/client.ts           [ ] WebSocket client → daemon
│       ├── jsonrpc/client.ts      [ ] JSON-RPC client → daemon (mirrors Electron path)
│       ├── webrtc/voice.ts        [ ] WebRTC voice uplink (audio capture + send)
│       ├── canvas/DesignCanvas.tsx[ ] Fabric.js design studio
│       ├── editor/CodeEditor.tsx  [ ] Monaco web-dev workbench
│       ├── chat/ChatPanel.tsx     [ ] text stream + thumbs up/down
│       ├── jobs/JobsPanel.tsx     [ ] cron job create/list/cancel + status
│       ├── robotics/RoboticsPanel.tsx [ ] NL cmd, map view, mission state, RDT ctrl
│       ├── crypto/CryptoPanel.tsx [ ] exploits/defi/tvl/audit/token/primitives tabs
│       └── components/ModalityFusion.tsx [ ]
│
├── electron/                      # ★ NEW — Native desktop shell wrapping the web UI
│   ├── package.json               [ ] electron + electron-builder
│   ├── main.ts                    [ ] BrowserWindow, single-instance, tray, menu
│   ├── preload.ts                 [ ] contextBridge IPC surface to renderer
│   ├── tray.ts                    [ ] system tray menu (show/hide/quit/quick-chat)
│   ├── menu.ts                    [ ] native application menu
│   ├── notifications.ts           [ ] native Notification wrapper
│   ├── ipc/                       [ ] ipcMain handlers
│   │   ├── daemon.ts              [ ] spawn/manage `omni daemon` child process
│   │   ├── jsonrpc.ts             [ ] proxy IPC ↔ JSON-RPC to daemon
│   │   └── shell.ts               [ ] open-external, autostart, deep-link
│   ├── autostart.ts               [ ] OS login-item / registry autostart
│   ├── electron-builder.yml       [ ] win/mac/linux packaging config
│   └── assets/                    [ ] tray icons, app icons
│
└── src/omni/
    ├── __init__.py                [ ]
    ├── __main__.py                [ ] `python -m omni` entry
    ├── cli.py                     [ ] Typer CLI: daemon/chat/profile/scan/.../jobs/robot
    ├── config.py                  [ ] load yaml + env + flag resolution
    │
    ├── daemon/                    # ★ UNIFIED daemon (replaces old app.py)
    │   ├── __init__.py            [ ]
    │   ├── server.py              [ ] uvicorn factory: mounts REST + WS + JSON-RPC + static
    │   ├── jsonrpc.py             [ ] JSON-RPC handler (Codex app-server-protocol style)
    │   ├── protocol.py            [ ] method registry: initialize/conversation/approval/...
    │   ├── rest.py                [ ] /v1/chat, /v1/chat/stream, /feedback, /health, /jobs/*
    │   ├── ws_handler.py          [ ] WebSocket: stream chat, route feedback, job events
    │   └── lifecycle.py           [ ] startup: health monitor + scheduler; shutdown hooks
    │
    ├── providers/
    │   ├── __init__.py            [ ]
    │   ├── base.py                [ ] ProviderBase ABC: complete/stream/embed/capabilities
    │   ├── mock.py                [ ] deterministic MockProvider (default)
    │   ├── nvidia_nim.py          [ ] NIM (vision/code/reasoning)
    │   ├── groq.py                [ ] Groq (text/streaming)
    │   ├── together.py            [ ] Together AI (Llama 405B/Mixtral/Qwen)
    │   ├── fireworks.py           [ ] Fireworks (fallback)
    │   ├── google_ai.py           [ ] Gemini 1.5 Pro (long ctx/video)
    │   ├── openrouter.py          [ ] meta-router (GPT-4o/Claude/DeepSeek)
    │   ├── huggingface.py         [ ] HF Inference (open models)
    │   ├── replicate.py           [ ] Replicate (image/video gen)
    │   └── cloudflare.py          [ ] Cloudflare Workers AI (edge)
    │
    ├── router/
    │   ├── __init__.py            [ ]
    │   ├── catalog.py             [ ] ProviderRegistry ← providers.yaml
    │   ├── router.py              [ ] ModelRouter (filter→rank→balance)
    │   ├── fallback.py            [ ] 3-tier fallback chain
    │   ├── translator.py          [ ] OpenAI↔Anthropic↔Gemini
    │   └── routing_matrix.py      [ ] task→(primary,fallback) lookup
    │
    ├── ratelimit/
    │   ├── __init__.py            [ ]
    │   ├── token_bucket.py        [ ] TokenBucket(rate, capacity)
    │   ├── manager.py             [ ] RateLimitManager (spec class)
    │   ├── health.py              [ ] HealthMonitor: ping, mark degraded
    │   └── circuit_breaker.py     [ ] CircuitBreaker (skip-until-reconnect)
    │
    ├── memory/
    │   ├── __init__.py            [ ]
    │   ├── store.py               [ ] ContinuousLearning (spec class) → ChromaDB
    │   ├── sqlite_store.py        [ ] SQLite + FTS5 mirror (dual-write)
    │   ├── search.py              [ ] SearchOrchestrator (fan-out→dedup→rerank)
    │   ├── taxonomy.py            [ ] observation types/concepts (claude-mem code.json)
    │   ├── curator.py             [ ] Curator: persist vs discard
    │   └── embeddings.py          [ ] sentence-transformers + mock fallback
    │
    ├── modal/
    │   ├── __init__.py            [ ]
    │   ├── session.py             [ ] MultimodalSession (spec class)
    │   ├── processors.py          [ ] Text/Voice/Vision/Video processors
    │   └── fusion.py              [ ] ModalityFusion: combine embeddings
    │
    ├── hardware/
    │   ├── __init__.py            [ ]
    │   └── profiler.py            [ ] HardwareProfiler (spec class) → deployment mode
    │
    ├── work/                      # ★ NEW — CONTINUOUS WORK (Celery + Redis)
    │   ├── __init__.py            [ ] celery_app = Celery(...)
    │   ├── celery_app.py          [ ] broker/backend config, autodiscover, serialization
    │   ├── tasks.py               [ ] @app.task fns: chat_task, crypto_scan_task, robot_mission_task
    │   ├── scheduler.py           [ ] beat schedule loader (jobs.yaml), Job CRUD → beat
    │   ├── jobs.py                [ ] Job model + store (SQLite), create/list/cancel
    │   ├── runner.py              [ ] run_worker(), run_beat() entry points
    │   └── retry.py               [ ] retry policy: exp backoff, max attempts, ETA
    │
    ├── robotics/                  # ★ NEW — ROBOTICS CONTROL CENTER
    │   ├── __init__.py            [ ]
    │   ├── command_parser.py      [ ] NL → structured goal (LLM-driven; mock heuristics)
    │   ├── mission.py             [ ] MissionStateMachine: idle→nav→arrive→manipulate→done
    │   ├── world.py               [ ] OccupancyGrid wrapper (PythonRobotics grid_map_lib)
    │   ├── planning/
    │   │   ├── __init__.py        [ ]
    │   │   ├── global_planner.py  [ ] A* / D* Lite adapters (PythonRobotics)
    │   │   ├── local_planner.py   [ ] DWA adapter (PythonRobotics)
    │   │   └── tracker.py         [ ] Move-to-Pose / Pure Pursuit adapters
    │   ├── kinematics/
    │   │   ├── __init__.py        [ ]
    │   │   ├── math_lib.py        [ ] thin wrapper over modern_robotics (FK/IK/Jacobian)
    │   │   └── dynamics.py        [ ] ForwardDynamics / ComputedTorque wrappers
    │   ├── localization/
    │   │   ├── __init__.py        [ ]
    │   │   └── ekf.py             [ ] EKF adapter (PythonRobotics) for pose fusion
    │   ├── ros_bridge.py          [ ] OMNI_ROS-gated: Twist/Odometry/LaserScan pub+sub (ros2py)
    │   ├── rdt_policy.py          [ ] OMNI_RDT-gated: load RDT-1B, encode instruction, step()
    │   ├── simulator.py           [ ] 2D grid sim for nav demos (no ROS/GPU needed)
    │   └── executor.py            [ ] wires mission→planning→tracking→(ros|sim), logs trajectory
    │
    ├── mcp/                       # ★ NEW (v3) — OMNI-as-MCP-SERVER (peer to OpenClaw)
    │   ├── __init__.py            [ ]
    │   ├── server.py              [ ] OmniMcpServer: lists tools, routes to subsystems
    │   ├── transport_stdio.py     [ ] stdio JSON-RPC transport (for local peer runtimes)
    │   ├── transport_http.py      [ ] streamable-HTTP transport (for remote peers)
    │   ├── tools.py               [ ] TOOLS registry: 15+ tool defs (crypto/robotics/jobs)
    │   └── errors.py              [ ] MCP-standard error codes (-32601/-32602/-32603)
    │
    ├── openclaw_bridge/           # ★ NEW (v3) — descriptor exporter
    │   ├── __init__.py            [ ]
    │   └── export.py              [ ] `python -m omni openclaw export` → openclaw.plugin.json
    │
    ├── tools/
    │   ├── __init__.py            [ ]
    │   ├── registry.py            [ ] ToolRegistry: discover+dispatch (MCP-style)
    │   ├── crypto/
    │   │   ├── __init__.py        [ ]
    │   │   ├── exploit_db.py      [ ] DeFiHackLabs loader/search
    │   │   ├── defi_analytics.py  [ ] iloss/compare/getProtocol/geckoPrice
    │   │   ├── tvl.py             [ ] DefiLlama bucket model
    │   │   ├── contract_analyzer.py [ ] static rules + AI review
    │   │   ├── token_safety.py    [ ] MUTABLE/BURNED/FROZEN/RENOUNCED
    │   │   ├── primitives.py      [ ] cryptopp+openssl catalog
    │   │   └── audit_checklist.py [ ] wallet/contract audit checklist
    │   ├── design/__init__.py     [ ] STUB: export/publish hooks (frontend-driven)
    │   ├── webdev/__init__.py     [ ] STUB: deploy hooks (frontend-driven)
    │   └── data_ml/__init__.py    [ ] STUB: dataset connectors (Pyodide client-side)
    │
    └── web/
        ├── __init__.py            [ ]
        └── static.py              [ ] serve frontend/dist (prod) or proxy to vite dev
```

**File count:** ~95 files (was ~90; +5 for v3 OpenClaw integration: `mcp/` × 5, `openclaw_bridge/` × 2, +1 config).

---

## 4. FEATURE SPECS

> Each feature uses the exact 8-part schema:
> **(a)** Purpose · **(b)** Research anchor · **(c)** Inputs/outputs · **(d)** Acceptance criteria · **(e)** UI · **(f)** CLI/API · **(g)** Test commands · **(h)** Status

---

### 4.1 Mock Provider (default execution backend)

**(a) Purpose.** Runs end-to-end with zero API keys. Returns deterministic responses and logs the routing decision (which real provider WOULD have been called + why).

**(b) Research anchor.** langchain `init_chat_model` factory; 9router translator pattern. Mock is how langchain/9router stay runnable without keys.

**(c) Inputs / outputs.**
```python
class MockProvider(ProviderBase):
    name = "mock"
    capabilities = {"text", "code", "reasoning", "vision"}
    def complete(self, messages: list[dict], **kw) -> Completion: ...
    def stream(self, messages: list[dict], **kw) -> Iterator[str]: ...
    def embed(self, text: str) -> list[float]: ...
```
`Completion` dataclass: `text`, `provider`, `model`, `tokens_in`, `tokens_out`, `routing_decision` (dict), `latency_ms`.

**(d) Acceptance criteria.**
- [ ] Same input → same output (deterministic, seeded by message hash)
- [ ] `routing_decision` dict contains: `would_call`, `reason`, `estimated_latency_ms`, `task_complexity`, `modality`
- [ ] `stream()` yields chunks (>=3) ending with full text
- [ ] `embed()` returns 384-dim list (matches sentence-transformers default)
- [ ] No network calls made (assert no socket opened)
- [ ] Works with `OMNI_LIVE=0` or unset
- [ ] Logs to stdout: `[mock] would route to <provider>: <reason>`

**(e) UI.** N/A (backend). Status badge in Settings shows "● Mock mode (no keys)".

**(f) CLI/API.** `python -m omni chat "hello"` · `POST /v1/chat` (when no live keys).

**(g) Test commands.**
```bash
python -m omni chat "explain reentrancy"
# expect: response text + routing_decision printed
python -c "from omni.providers.mock import MockProvider; \
  p=MockProvider(); print(p.complete([{'role':'user','content':'hi'}]).routing_decision)"
# expect: dict with would_call, reason, etc.
```

**(h) Status.** [ ] todo

---

### 4.2 Live Provider Adapters (9 providers)

**(a) Purpose.** Make real OpenAI-compatible HTTP calls when `OMNI_LIVE=1` and a key is present. Each provider is a thin `ProviderBase` subclass.

**(b) Research anchor.** anything-llm one-class-per-provider folder; 9router translator; spec §1 provider table.

**(c) Inputs / outputs.**
```python
class ProviderBase(ABC):
    name: str
    base_url: str
    capabilities: set[str]
    rate_limit_per_min: int
    @abstractmethod
    def complete(self, messages, **kw) -> Completion: ...
    @abstractmethod
    def stream(self, messages, **kw) -> Iterator[str]: ...
```
9 subclasses: `NvidiaNimProvider`, `GroqProvider`, `TogetherProvider`, `FireworksProvider`, `GoogleAIProvider`, `OpenRouterProvider`, `HuggingfaceProvider`, `ReplicateProvider`, `CloudflareProvider`.

**(d) Acceptance criteria.**
- [ ] Each provider reads its key from env (e.g. `NVIDIA_NIM_API_KEY`)
- [ ] Provider skipped (returns None / raises `ProviderNotConfigured`) if key missing
- [ ] All use `httpx` with 30s timeout
- [ ] Request body normalized to provider's format via `translator.py`
- [ ] 429 response → raises `RateLimitHit` (caught by circuit breaker)
- [ ] 5xx/timeout → raises `ProviderError` (caught by fallback chain)
- [ ] `stream()` parses SSE correctly
- [ ] Each provider declares correct `capabilities` per spec §1 table:
  - NIM: {vision, code, reasoning} · Groq: {text, streaming} · Together: {text, code}
  - Google: {vision, video, long_context} · Replicate: {image_gen, video_gen}
  - Cloudflare: {text, edge} · HF: {text, embeddings} · OpenRouter: {text, code, reasoning}
- [ ] `OMNI_LIVE=0` → all live adapters short-circuit to MockProvider

**(e) UI.** Settings → Provider Status table (see §6).

**(f) CLI/API.** `OMNI_LIVE=1 python -m omni chat "hello"`.

**(g) Test commands.**
```bash
# without keys → mock
python -m omni chat "hi"
# with a single key
set OMNI_LIVE=1 && set GROQ_API_KEY=gsk_... && python -m omni chat "hi"
# expect: real Groq response OR graceful fallback to mock if key invalid
python -c "from omni.providers.groq import GroqProvider; \
  import os; os.environ['GROQ_API_KEY']=''; \
  print(GroqProvider()._configured())"  # expect: False
```

**(h) Status.** [ ] todo

---

### 4.3 Model Router (capability-based routing)

**(a) Purpose.** Distribute tasks across providers based on capability, not brand. The spec's core routing primitive.

**(b) Research anchor.** spec §1 (filter→rank→balance); langchain registry; oh-my-openagent category routing.

**(c) Inputs / outputs.**
```python
class ModelRouter:
    def __init__(self, registry: ProviderRegistry, rate_mgr: RateLimitManager): ...
    def route_request(self, task_complexity: str, modality: str,
                      urgency: str = "normal") -> ProviderBase: ...
    # pipeline: filter_healthy → filter_rate_available → rank_by_capability → load_balance
```

**(d) Acceptance criteria.**
- [ ] `filter_healthy(modality)` excludes providers with health != healthy
- [ ] `filter_rate_available(candidates)` excludes providers with empty token bucket
- [ ] `rank_by_capability(candidates, task_complexity)` sorts by capability match score
- [ ] `load_balance(candidates, urgency)` round-robins among top-N (urgency=high → top-1)
- [ ] Returns `MockProvider` if no live provider available (never crashes)
- [ ] Quick chat (low/text) → prefers Groq > Cloudflare
- [ ] Code gen (med-high/code) → prefers NIM > Together
- [ ] Image analysis (med/vision) → prefers Google > NIM
- [ ] Long doc (high/long_context) → prefers Google > OpenRouter
- [ ] Routing decision logged with full pipeline trace
- [ ] Respects routing_matrix.yaml overrides

**(e) UI.** Chat pane shows "Routed via: Groq (text/low)" badge.

**(f) CLI/API.** Internal — invoked by `omni chat` and `/v1/chat`.

**(g) Test commands.**
```bash
python -c "
from omni.router.router import ModelRouter
from omni.router.catalog import ProviderRegistry
from omni.ratelimit.manager import RateLimitManager
r = ModelRouter(ProviderRegistry.load(), RateLimitManager([]))
print(r.route_request('low','text').name)       # expect: groq or mock
print(r.route_request('high','vision').name)    # expect: google_ai or nim
print(r.route_request('high','code').name)      # expect: nvidia_nim
"
```

**(h) Status.** [ ] todo

---

### 4.4 Rate-Limit Manager + Token Bucket

**(a) Purpose.** Enforce per-provider free-tier limits; surface remaining capacity to router.

**(b) Research anchor.** 9router (quota tracking + reset countdowns); langchain `rate_limiters`; spec §1 rate table.

**(c) Inputs / outputs.**
```python
class TokenBucket:
    def __init__(self, rate_per_min: int, capacity: int | None = None): ...
    def try_consume(self, n: int = 1) -> bool: ...
    def available(self) -> float: ...
    def seconds_until_available(self, n: int = 1) -> float: ...

class RateLimitManager:
    def __init__(self, providers: list): ...
    def route_request(self, task_complexity, modality, urgency) -> Provider: ...
```

**(d) Acceptance criteria.**
- [ ] TokenBucket starts full (capacity = rate)
- [ ] `try_consume(1)` decrements; returns False when empty
- [ ] Refills at `rate_per_min / 60` tokens/sec
- [ ] `seconds_until_available` returns correct wait time
- [ ] Per-provider limits from `config/providers.yaml`:
  - NIM 10/min · Groq 30/min · Google 15/min · others from spec §1
- [ ] RateLimitManager excludes empty-bucket providers from candidates
- [ ] `/health` returns each provider's `available` count
- [ ] Thread-safe (uses `threading.Lock`)
- [ ] Bucket state persists across requests in-process

**(e) UI.** Settings → Provider Status:
```
┌─ Provider Status ──────────────────────┐
│ Provider      Rate   Avail   Health    │
│ NVIDIA NIM    10/min  8/10   ● healthy │
│ Groq         30/min 28/30   ● healthy │
│ Gemini       15/min  0/15   ◐ limited │
└────────────────────────────────────────┘
```

**(f) CLI/API.** `python -m omni status` · `GET /health`.

**(g) Test commands.**
```bash
python -m omni status
python -c "
from omni.ratelimit.token_bucket import TokenBucket
b = TokenBucket(10)
for _ in range(12): print(b.try_consume(), round(b.available(),1))
"
# expect: True x10 then False, False
```

**(h) Status.** [ ] todo

---

### 4.5 Circuit Breaker

**(a) Purpose.** Pause failing providers; probe periodically; resume when healthy.

**(b) Research anchor.** browser-use `watchdog_base.py` (skip-until-reconnect pattern).

**(c) Inputs / outputs.**
```python
class CircuitBreaker:
    CLOSED = "closed"; OPEN = "open"; HALF_OPEN = "half_open"
    def __init__(self, failure_threshold=5, cooldown_sec=60): ...
    def record_success(self): ...
    def record_failure(self): ...
    def allow(self) -> bool: ...
    @property
    def state(self) -> str: ...
```

**(d) Acceptance criteria.**
- [ ] Starts CLOSED (allows all)
- [ ] N consecutive failures → OPEN (blocks all)
- [ ] After `cooldown_sec` → HALF_OPEN (allows 1 probe)
- [ ] Probe success → CLOSED; probe failure → OPEN (reset cooldown)
- [ ] `record_success` resets failure counter when CLOSED
- [ ] Router checks `breaker.allow()` before routing to a provider
- [ ] State transitions logged

**(e) UI.** Provider Status shows ◐ for half-open, ○ for open.

**(f) CLI/API.** `GET /health` includes breaker state per provider.

**(g) Test commands.**
```bash
python -c "
from omni.ratelimit.circuit_breaker import CircuitBreaker
cb = CircuitBreaker(failure_threshold=3, cooldown_sec=1)
for _ in range(3): cb.record_failure()
print(cb.state, cb.allow())  # expect: open False
import time; time.sleep(1.1)
print(cb.state, cb.allow())  # expect: half_open True
"
```

**(h) Status.** [ ] todo

---

### 4.6 Health Monitor

**(a) Purpose.** Background task pings providers; marks degraded/unhealthy.

**(b) Research anchor.** 9router real-time quota tracking; deer-flow background workers.

**(c) Inputs / outputs.**
```python
class HealthMonitor:
    def __init__(self, registry, interval_sec=300): ...
    async def start(self): ...           # asyncio task
    async def stop(self): ...
    def status(self) -> dict: ...        # {provider: {state, latency_ms, last_check}}
```

**(d) Acceptance criteria.**
- [ ] Pings each provider's `/models` or health endpoint every `interval_sec`
- [ ] Mock provider always reports healthy
- [ ] Unconfigured providers (no key) marked `unconfigured` (not unhealthy)
- [ ] Timeout >5s → `degraded`
- [ ] Connection error → `unhealthy` + opens circuit breaker
- [ ] `status()` returns latency_ms per provider
- [ ] Runs as asyncio task inside FastAPI app (started on startup event)

**(e) UI.** Provider Status table reads from `GET /health`.

**(f) CLI/API.** `GET /health`.

**(g) Test commands.**
```bash
python -c "
import asyncio
from omni.ratelimit.health import HealthMonitor
from omni.router.catalog import ProviderRegistry
hm = HealthMonitor(ProviderRegistry.load())
asyncio.run(hm.check_once())
print(hm.status())
"
```

**(h) Status.** [ ] todo

---

### 4.7 Continuous Learning Memory (dual-write store)

**(a) Purpose.** Store every interaction in BOTH SQLite+FTS5 and ChromaDB for hybrid recall. The spec's `ContinuousLearning` class.

**(b) Research anchor.** claude-mem (dual-write, 4-layer architecture); spec §2.

**(c) Inputs / outputs.**
```python
class ContinuousLearning:
    def __init__(self, db_path="data/omni.db", chroma_path="data/chroma"): ...
    def learn_from_interaction(self, query, response, provider_used, user_feedback): ...
    def add(self, text, embedding, metadata): ...
    def similarity_search(self, query_embedding, k=5): ...
```

**(d) Acceptance criteria.**
- [ ] SQLite `observations` table: id, content, embedding_blob, metadata_json, feedback, timestamp, content_hash
- [ ] SQLite `observations_fts` FTS5 virtual table mirrors content
- [ ] ChromaDB collection `omni_memory` mirrors same data
- [ ] `learn_from_interaction` writes to BOTH stores (atomic-ish: SQLite first, then Chroma)
- [ ] `feedback` stored as `"positive"|"negative"|"none"`
- [ ] `content_hash` = SHA256(query+response)[:16] (dedup key)
- [ ] Duplicate content_hash → upsert, not insert
- [ ] `metadata` includes: provider, task_type, timestamp
- [ ] ChromaDB unavailable → falls back to SQLite-only (logs warning)
- [ ] Stores created on first run (no manual migration)

**(e) UI.** Chat pane "💡 Memory used" indicator when context injected.

**(f) CLI/API.** `POST /feedback` triggers `learn_from_interaction`.

**(g) Test commands.**
```bash
python -c "
from omni.memory.store import ContinuousLearning
cl = ContinuousLearning(':memory:', chroma_path=None)  # sqlite-only test
cl.learn_from_interaction('q','r','mock','positive')
print(cl.similarity_search([0.1]*384, k=1))
"
```

**(h) Status.** [ ] todo

---

### 4.8 Search Orchestrator (progressive disclosure)

**(a) Purpose.** Fan out query to FTS5 + vector → dedupe → rerank. 3-tier token-budgeted disclosure.

**(b) Research anchor.** claude-mem `SearchOrchestrator` + `ResponseProcessor`; progressive disclosure (search→timeline→detail).

**(c) Inputs / outputs.**
```python
class SearchOrchestrator:
    def search(self, query: str, k: int = 5) -> list[Observation]: ...
    def enhance_prompt(self, current_query: str) -> str: ...
    # tiers: summary (~50tok) → timeline → detail (~500tok)
```

**(d) Acceptance criteria.**
- [ ] Runs FTS5 query AND vector similarity in parallel
- [ ] Merges results, dedupes by content_hash
- [ ] Reranks by: vector_distance, feedback=positive boost, recency
- [ ] `enhance_prompt` injects top-k positive-feedback observations as context
- [ ] Injected context wrapped in `<memory>...</memory>` tags
- [ ] Token budget enforced (inject max ~500 tokens)
- [ ] Empty memory → returns prompt unchanged
- [ ] Negative-feedback observations excluded from injection

**(e) UI.** Chat shows "📚 3 memories injected" badge.

**(f) CLI/API.** Internal — called by router before model call.

**(g) Test commands.**
```bash
python -c "
from omni.memory.search import SearchOrchestrator
from omni.memory.store import ContinuousLearning
cl = ContinuousLearning(':memory:', None)
cl.learn_from_interaction('use camelCase for js','ok','mock','positive')
so = SearchOrchestrator(cl)
print(so.enhance_prompt('naming for javascript'))
"
# expect: prompt contains <memory> with camelCase note
```

**(h) Status.** [ ] todo

---

### 4.9 Feedback Loop (thumbs up/down)

**(a) Purpose.** User rating triggers memory update + prompt refinement.

**(b) Research anchor.** spec §2 feedback loop; claude-mem `memory_record_decision`.

**(c) Inputs / outputs.**
```python
# POST /feedback
{"message_id": "...", "positive": true|false, "comment": "optional"}
→ {"status": "learned", "observation_id": "..."}
```

**(d) Acceptance criteria.**
- [ ] Frontend thumbs-up → POST /feedback {positive:true}
- [ ] Thumbs-down → POST /feedback {positive:false}
- [ ] Backend updates observation.feedback for that message_id
- [ ] Negative feedback triggers `trigger_prompt_refinement` (logs refinement opportunity)
- [ ] Positive feedback boosts that observation in future rerank
- [ ] Returns observation_id for traceability
- [ ] Idempotent: same message_id + rating → no duplicate write

**(e) UI.** Chat message footer:
```
[response text]
👍  👎   · routed via Groq · 234 tokens
```

**(f) CLI/API.** `POST /feedback`.

**(g) Test commands.**
```bash
curl -X POST http://localhost:8000/feedback \
  -H "Content-Type: application/json" \
  -d "{\"message_id\":\"abc\",\"positive\":true}"
# expect: {"status":"learned","observation_id":"..."}
```

**(h) Status.** [ ] todo

---

### 4.10 Curator

**(a) Purpose.** Decide what to persist vs discard to prevent memory bloat.

**(b) Research anchor.** hermes-agent `curator.py`.

**(c) Inputs / outputs.**
```python
class Curator:
    def should_persist(self, query, response, feedback) -> bool: ...
    def should_promote(self, observation) -> bool: ...   # short→long term
    def evict_candidates(self, limit=10000) -> list: ... # LRU + low-value
```

**(d) Acceptance criteria.**
- [ ] Trivial queries ("hi", "thanks") → `should_persist` False
- [ ] Queries with negative feedback but informative → persisted (as anti-pattern)
- [ ] Repeated near-duplicate queries → not re-persisted
- [ ] `evict_candidates` returns oldest + lowest-feedback when over limit
- [ ] Promotion: observation accessed >3 times → flagged long_term
- [ ] Curator runs on every `learn_from_interaction`

**(e) UI.** Settings → Memory: shows count, evicted count.

**(f) CLI/API.** `python -m omni memory stats`.

**(g) Test commands.**
```bash
python -c "
from omni.memory.curator import Curator
c = Curator()
print(c.should_persist('hi','hello','none'))        # False
print(c.should_persist('explain reentrancy','...','positive'))  # True
"
```

**(h) Status.** [ ] todo

---

### 4.11 Multimodal Session + Modality Fusion

**(a) Purpose.** Handle text/voice/vision/video simultaneously; fuse embeddings; route by dominant modality.

**(b) Research anchor.** spec §3; deer-flow parallel sub-agent exec; gemini-cli two-stage tool.

**(c) Inputs / outputs.**
```python
class MultimodalSession:
    def __init__(self): ...
    def process(self, inputs: MultimodalInput) -> RoutingResult: ...

class ModalityFusion:
    def combine(self, text_emb, voice_emb, vision_emb, video_emb) -> FusedEmbedding: ...
    def dominant_modality(self, fused) -> str: ...
```

**(d) Acceptance criteria.**
- [ ] All 4 processors run in parallel (asyncio.gather)
- [ ] Missing modality → zero-vector embedding (no crash)
- [ ] Fusion weighted-sums embeddings (text weight 0.4, vision 0.3, voice 0.2, video 0.1)
- [ ] `dominant_modality` returns modality with highest contribution
- [ ] Result routed via ModelRouter using dominant modality
- [ ] Vision processor accepts image bytes/path
- [ ] Voice processor accepts audio bytes (transcription is TODO §10)

**(e) UI.** Modality switcher in App.tsx (see §6).

**(f) CLI/API.** `POST /v1/chat` accepts multipart (text + files).

**(g) Test commands.**
```bash
python -c "
from omni.modal.session import MultimodalSession
s = MultimodalSession()
r = s.process(MultimodalInput(text='hello'))
print(r.dominant_modality)  # text
"
```

**(h) Status.** [ ] todo

---

### 4.12 Hardware Profiler + Deployment Mode

**(a) Purpose.** Detect hardware; recommend cloud_only/hybrid/local_first/fully_local.

**(b) Research anchor.** spec §5; daytona BYO-runner; open-design/firecrawl Ollama endpoints.

**(c) Inputs / outputs.**
```python
class HardwareProfiler:
    def __init__(self): ...
        # cpu_cores, ram_gb, has_gpu, gpu_vram, network_speed
    def select_deployment_mode(self) -> str: ...
        # cloud_only | hybrid | local_first | fully_local
    def to_dict(self) -> dict: ...
```

**(d) Acceptance criteria.**
- [ ] `cpu_cores` = `os.cpu_count()`
- [ ] `ram_gb` = `psutil.virtual_memory().total / 1e9`
- [ ] `has_gpu` = `torch.cuda.is_available()` (torch optional; False if missing)
- [ ] `gpu_vram` read from torch when available, else 0
- [ ] `network_speed` measured via small HTTP download (mock if offline)
- [ ] Mode thresholds (spec §5):
  - ram<4 & no gpu → cloud_only
  - ram<8 & gpu_vram<8 → hybrid
  - ram>=16 & gpu_vram>=12 → local_first
  - ram>=32 & gpu_vram>=24 → fully_local
- [ ] `python -m omni profile` prints full report

**(e) UI.** Settings → Hardware tab shows profile + recommended mode.

**(f) CLI/API.** `python -m omni profile`.

**(g) Test commands.**
```bash
python -m omni profile
# expect: CPU/RAM/GPU/Net table + deployment mode
```

**(h) Status.** [ ] todo

---

### 4.13 Crypto: Exploit DB

**(a) Purpose.** Load and search DeFiHackLabs' 725-incident exploit catalog.

**(b) Research anchor.** DeFiHackLabs (Poc-template.sol, 7 root-cause tags, 725 PoCs).

**(c) Inputs / outputs.**
```python
class ExploitDB:
    def __init__(self, path="data/defi_exploits.json"): ...
    def search(self, root_cause=None, protocol=None, chain=None) -> list[Exploit]: ...
    def by_id(self, exploit_id) -> Exploit: ...
    def root_causes(self) -> list[str]: ...
```
Schema (defi_exploits.json): `{id, chain, protocol, date, root_cause, attacker, tx_hash, postmortem_url, summary}`.

**(d) Acceptance criteria.**
- [ ] Loads `data/defi_exploits.json` (~20 seeded entries)
- [ ] Loader supports ingesting full 725 if file replaced
- [ ] `search(root_cause="reentrancy")` returns only reentrancy incidents
- [ ] `search(protocol="curve")` case-insensitive
- [ ] `search(chain="ethereum")` filters by chain
- [ ] `root_causes()` returns the 7 tags: price_manipulation, flashloan, reentrancy, precision_loss, business_logic, donation_inflation, signature_replay
- [ ] Missing file → graceful empty list + warning
- [ ] Malformed JSON → graceful error, skips bad entries

**(e) UI.** Crypto pane → "Exploit DB" tab: searchable table.

**(f) CLI/API.** `python -m omni crypto exploits --root-cause reentrancy`.

**(g) Test commands.**
```bash
python -m omni crypto exploits --root-cause reentrancy
python -m omni crypto exploits --protocol curve
```

**(h) Status.** [ ] todo

---

### 4.14 Crypto: DeFi Analytics

**(a) Purpose.** IL calculation, strategy comparison, price/TVL lookups.

**(b) Research anchor.** defi.md (`iloss`, `compare`, `farmSimulate`, `geckoPrice`, `getProtocol`).

**(c) Inputs / outputs.**
```python
def iloss(ratio: float, numerical: bool = False) -> float | str: ...
def compare(days, var_A, var_B, rw_pool_A, rw_pool_B, rw_pool_AB, fees_AB) -> dict: ...
def farmSimulate(tokens, apr) -> dict: ...
def geckoPrice(ids: list[str], currencies: list[str]) -> dict: ...   # live or cached
def getProtocol(name: str) -> dict: ...                              # live or cached
```

**(d) Acceptance criteria.**
- [ ] `iloss(0.5)` returns correct IL % (matches defi.md formula)
- [ ] `iloss(0.5, numerical=True)` returns float
- [ ] `compare(...)` returns dict with hodl/stake/farm values
- [ ] `geckoPrice` hits CoinGecko when network available; returns cached sample otherwise
- [ ] `getProtocol` hits DefiLlama when available; cached otherwise
- [ ] No network → functions still return (cached/mock), never crash
- [ ] All math matches defi.md reference formulas

**(e) UI.** Crypto pane → "DeFi Analytics" tab: IL slider, compare form.

**(f) CLI/API.** `python -m omni defi iloss 0.3` · `python -m omni defi compare ...`.

**(g) Test commands.**
```bash
python -m omni defi iloss 0.3
python -m omni defi iloss 0.5 --numerical
```

**(h) Status.** [ ] todo

---

### 4.15 Crypto: TVL Bucket Model

**(a) Purpose.** Decompose protocol assets into DefiLlama's standard buckets.

**(b) Research anchor.** DefiLlama-Adapters (tvl/staking/pool2/borrowed/ownTokens + registries).

**(c) Inputs / outputs.**
```python
def decompose_tvl(protocol_data: dict) -> dict:
    # returns {tvl, staking, pool2, borrowed, ownTokens}
```

**(d) Acceptance criteria.**
- [ ] Returns all 5 buckets (zero if absent)
- [ ] `tvl` = sum of contract-held tokens
- [ ] `staking` = governance-token staked (excl. pool2)
- [ ] `pool2` = LP tokens staked in protocol's own pool
- [ ] `borrowed` = debt outstanding
- [ ] `ownTokens` = protocol's treasury of its own token
- [ ] Validates input has required fields

**(e) UI.** Crypto pane → "TVL" tab: stacked bar chart per bucket.

**(f) CLI/API.** `python -m omni defi tvl <protocol>`.

**(g) Test commands.**
```bash
python -m omni defi tvl aave
```

**(h) Status.** [ ] todo

---

### 4.16 Crypto: Contract Analyzer

**(a) Purpose.** Static-analysis vulnerability detection on Solidity + AI-assisted review.

**(b) Research anchor.** DeFiHackLabs vulnerability patterns; spec §4.4.

**(c) Inputs / outputs.**
```python
def analyze_contract(source: str) -> ContractReport:
    # returns {findings: list[Finding], risk_score, summary}
```
Rules: reentrancy (external call before state update), integer overflow (unchecked math), access control (missing onlyOwner), unchecked external call, tx.origin usage.

**(d) Acceptance criteria.**
- [ ] Detects reentrancy pattern (`.call.value` before balance decrement)
- [ ] Detects unchecked math (no SafeMath / no `unchecked` pragma <0.8)
- [ ] Detects missing access control on critical fns
- [ ] Detects `tx.origin` in auth checks
- [ ] Each finding has: {line, severity, rule, description, suggestion}
- [ ] `risk_score` 0-100 (higher = riskier)
- [ ] AI review prompt template generated for router
- [ ] Empty/malformed input → graceful "unable to parse"
- [ ] No false positives on SafeMath-using contracts

**(e) UI.** Crypto pane → "Contract Audit": paste box + report.

**(f) CLI/API.** `python -m omni scan --sol path/to/Contract.sol`.

**(g) Test commands.**
```bash
python -m omni scan --sol examples/Vulnerable.sol
# expect: findings list with reentrancy flagged
```

**(h) Status.** [ ] todo

---

### 4.17 Crypto: Token Safety Scorer

**(a) Purpose.** Score Solana tokens on mint-authority safety.

**(b) Research anchor.** Solana_Memecoin_Sniper_Bot `tokenFilter` (MUTABLE/BURNED/FROZEN/RENOUNCED).

**(c) Inputs / outputs.**
```python
def score_token(mint_info: dict) -> TokenSafetyReport:
    # returns {checks: dict, score: 0-100, band: "safe"|"caution"|"risky"}
```

**(d) Acceptance criteria.**
- [ ] Checks: mint_authority_renounced, freeze_authority_renounced, lp_burned, supply_locked
- [ ] Each check: {passed: bool, detail: str}
- [ ] All pass → band "safe", score 90+
- [ ] Mint mutable → band "risky" (auto-fail)
- [ ] Freeze active → band "risky"
- [ ] 2 checks fail → "caution"
- [ ] Works on mock mint_info dict (no RPC required for test)

**(e) UI.** Crypto pane → "Token Safety": paste mint address → scorecard.

**(f) CLI/API.** `python -m omni crypto token-safety <mint>`.

**(g) Test commands.**
```bash
python -m omni crypto token-safety So11111111111111111111111111111111
```

**(h) Status.** [ ] todo

---

### 4.18 Crypto: Primitives Catalog

**(a) Purpose.** Indexed catalog of crypto algorithms (encrypt/hash/sign/KDF) for "which primitive for this job."

**(b) Research anchor.** cryptopp.md + openssl.md primitive catalogs.

**(c) Inputs / outputs.**
```python
def recommend(task: str, constraints: dict = None) -> list[Primitive]: ...
def lookup(name: str) -> Primitive: ...
def list_by_category(category: str) -> list[Primitive]: ...
# categories: symmetric, asymmetric, hash, mac, kdf, aead, signature
```

**(d) Acceptance criteria.**
- [ ] Catalog seeded from cryptopp + openssl: AES, ChaCha20-Poly1305, RSA, ECDSA, ed25519, SHA-256, BLAKE2, HKDF, scrypt, Argon2, ML-KEM, ML-DSA, etc. (~40 entries)
- [ ] `recommend("encrypt fast aead")` → ChaCha20-Poly1305, AES-GCM
- [ ] `recommend("password storage")` → Argon2, scrypt, PBKDF2
- [ ] `recommend("post-quantum")` → ML-KEM, ML-DSA, SLH-DSA
- [ ] `lookup("AES")` returns category, variants, notes, source lib
- [ ] `list_by_category("hash")` returns all hashes

**(e) UI.** Crypto pane → "Primitives": searchable catalog.

**(f) CLI/API.** `python -m omni crypto primitives --recommend "password storage"`.

**(g) Test commands.**
```bash
python -m omni crypto primitives --recommend "encrypt fast"
python -m omni crypto primitives --list hash
```

**(h) Status.** [ ] todo

---

### 4.19 Unified Daemon (JSON-RPC + REST + WS) ★ REVISED

**(a) Purpose.** ONE persistent process serving Electron (JSON-RPC), web (REST/WS), and CLI. Codex-pattern.

**(b) Research anchor.** codex `app-server-protocol` + `app-server-daemon` (v1/v2 JSON-RPC method set); deer-flow FastAPI gateway.

**(c) Inputs / outputs.**
```
JSON-RPC (over WS or HTTP POST /rpc):
  initialize(params) → {capabilities, protocolVersion}
  conversation/start(messages) → {conversation_id}
  conversation/event subscription (streamed: token, tool_call, approval_request, done)
  conversation/interrupt(id) → {ok}
  approval/respond(id, decision) → {ok}
  job/list · job/create · job/cancel · job/status
  rpc.discover → list of methods
REST:
  POST /v1/chat · POST /v1/chat/stream · POST /feedback · GET /health
  GET /jobs · POST /jobs · DELETE /jobs/<id> · GET /jobs/<id>
WS:
  /ws bidirectional (chat chunks, feedback, job events, robot mission events)
GET / → frontend/dist (prod) or proxy to vite dev
```

**(d) Acceptance criteria.**
- [ ] `omni daemon` starts uvicorn on :8000
- [ ] JSON-RPC methods discoverable via `rpc.discover`
- [ ] `initialize` returns protocolVersion + capabilities
- [ ] Conversation streams events matching Codex shape (token/tool_call/approval/done)
- [ ] REST `/v1/chat` routes via ModelRouter + enhances via SearchOrchestrator + stores memory
- [ ] `/v1/chat/stream` returns SSE chunks
- [ ] WS `/ws` streams chunks + handles feedback + job/robot events
- [ ] `/feedback` idempotent
- [ ] `/health` aggregates rate-limiter + health + breaker
- [ ] `/` serves frontend if built, else proxy/placeholder
- [ ] Startup starts HealthMonitor + (optional) Celery beat; shutdown stops cleanly
- [ ] CORS for web origin
- [ ] JSON errors (no 500 HTML)

**(e) UI.** Consumed by web + Electron.

**(f) CLI/API.** `python -m omni daemon`.

**(g) Test commands.**
```bash
python -m omni daemon &
curl http://localhost:8000/health
curl -X POST http://localhost:8000/rpc -H "Content-Type: application/json" \
  -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{}}"
```

**(h) Status.** [ ] todo

---

### 4.20 Continuous Work Scheduler (Celery + Redis) ★ NEW

**(a) Purpose.** Run distributed, persistent, long-lived tasks (days/months). Cron triggers, retries, resumable across daemon restarts.

**(b) Research anchor.** AnythingLLM (Bree+p-queue), deer-flow (12 background workers), standard Celery/Redis.

**(c) Inputs / outputs.**
```python
# celery_app.py
app = Celery("omni", broker=REDIS_URL, backend=REDIS_URL)
app.conf.beat_schedule = load_beat("config/jobs.yaml")

# tasks.py
@app.task(bind=True, max_retries=5)
def chat_task(self, messages, **kw): ...           # async chat
@app.task
def crypto_scan_task(contract_path, interval=None): ...
@app.task
def robot_mission_task(goal_json): ...             # long-running robotics
@app.task
def memory_maintenance_task(): ...                 # curator + evict

# jobs.py
class JobStore:
    def create(self, name, task, cron=None, interval=None, params=None) -> Job: ...
    def list(self) -> list[Job]: ...
    def cancel(self, job_id) -> bool: ...
    def status(self, job_id) -> JobStatus: ...     # pending/running/success/failed/retry
```

**(d) Acceptance criteria.**
- [ ] `omni daemon --with-scheduler` starts worker + beat alongside daemon (or run separately)
- [ ] `python -m omni worker` and `python -m omni beat` are standalone entry points
- [ ] Jobs persisted to SQLite (survive daemon restart)
- [ ] Cron (`*/5 * * * *`), interval (seconds), and one-shot (ETA) triggers supported
- [ ] A multi-hour/multi-day task completes and reports (test sleep task)
- [ ] Failed task retries with exponential backoff, respects max_retries
- [ ] Job status queryable via `GET /jobs/<id>` and JSON-RPC `job/status`
- [ ] Long-running task streamable progress via WS job events
- [ ] Graceful: Redis unavailable → daemon still serves REST/JSON-RPC (jobs degrade, logged)
- [ ] `config/jobs.yaml` seeds default schedule (e.g., nightly memory maintenance)
- [ ] Cancel terminates running task (revokes + signals)

**(e) UI.** Jobs panel (see §6.5).
```
┌─ Continuous Work ─────────────────────────────────────┐
│ [+ New Job]                                           │
│ ───────────────────────────────────────────────────── │
│ ID   Name             Schedule      Status   Last Run │
│ 12   nightly-curator  0 3 * * *     ● idle   03:00    │
│ 13   scan-curve       */30 * * * *  ● running 14:32   │
│ 14   robot-patrol     every 60s     ◐ retry   —       │
│ ───────────────────────────────────────────────────── │
│ [Cancel] [View Logs] [Pause]                          │
└───────────────────────────────────────────────────────┘
```

**(f) CLI/API.**
```
python -m omni worker
python -m omni beat
python -m omni jobs list
python -m omni jobs create --name X --task crypto_scan_task --cron "*/30 * * * *"
python -m omni jobs cancel <id>
GET /jobs · POST /jobs · DELETE /jobs/<id> · GET /jobs/<id>
JSON-RPC: job/list · job/create · job/cancel · job/status
```

**(g) Test commands.**
```bash
# Requires Redis running (docker run -p 6379:6379 redis)
python -m omni worker &      # terminal 1
python -m omni beat &        # terminal 2
python -m omni jobs create --name test --task omni.work.tasks.debug_task --interval 10
python -m omni jobs list     # expect: status flips to running/success every 10s
python -m omni jobs cancel <id>
# long task: create a 1-hour task, kill daemon, restart, confirm it resumes
```

**(h) Status.** [ ] todo

---

### 4.21 Robotics: NL Command Parser ★ NEW

**(a) Purpose.** Parse "go to the kitchen and find the red cup" into structured goal(s).

**(b) Research anchor.** spec §4.5; LLM tool-use; RDT instruction encoding.

**(c) Inputs / outputs.**
```python
class CommandParser:
    def parse(self, text: str) -> MissionPlan:
        # → MissionPlan(subtasks=[NavigateTo(loc='kitchen'), Manipulate(obj='red cup', action='find')])
```
Uses router when live; deterministic heuristic parser otherwise (regex for "go to X", "find/grab/pick up the Y").

**(d) Acceptance criteria.**
- [ ] "go to kitchen" → NavigateTo(kitchen)
- [ ] "find the red cup" → Manipulate(red cup, find)
- [ ] "pick up the red cup in the kitchen" → [NavigateTo(kitchen), Manipulate(red cup, pick_up)]
- [ ] Compound commands split into ordered subtasks
- [ ] Mock heuristic works without LLM
- [ ] Live LLM parser used when `OMNI_LIVE=1`
- [ ] Unknown command → returns clarification request
- [ ] Returns confidence score

**(e) UI.** Robotics pane: command box + parsed plan preview.

**(f) CLI/API.** `python -m omni robot parse "go to the kitchen and find the red cup"`.

**(g) Test commands.**
```bash
python -m omni robot parse "go to the kitchen"
python -m omni robot parse "pick up the red cup in the kitchen"
```

**(h) Status.** [ ] todo

---

### 4.22 Robotics: Mission State Machine ★ NEW

**(a) Purpose.** Orchestrate subtasks through idle→navigate→arrive→manipulate→done.

**(b) Research anchor.** PythonRobotics `MissionPlanning/state_machine.py` + `behavior_tree.py`.

**(c) Inputs / outputs.**
```python
class MissionStateMachine:
    STATES = ["idle","navigating","arrived","manipulating","done","failed"]
    def start(self, plan: MissionPlan): ...
    def tick(self) -> State: ...        # advance one step
    def on_event(self, event): ...      # arrived, object_found, grasp_success, error
    @property
    def current(self) -> str: ...
```

**(d) Acceptance criteria.**
- [ ] Starts idle
- [ ] `start(plan)` → navigating (if NavigateTo first)
- [ ] `on_event("arrived")` → arrived → manipulating (if next subtask)
- [ ] `on_event("grasp_success")` → done
- [ ] `on_event("error")` → failed
- [ ] `tick()` executes the active subtask's executor
- [ ] Full plan completes through all subtasks in sim
- [ ] State transitions logged with timestamps

**(e) UI.** Robotics pane: mission progress timeline (state badges).

**(f) CLI/API.** `python -m omni robot run "go to the kitchen and find the red cup"`.

**(g) Test commands.**
```bash
python -m omni robot run "go to the kitchen" --sim
python -m omni robot run "go to the kitchen and find the red cup" --sim
```

**(h) Status.** [ ] todo

---

### 4.23 Robotics: World + Path Planning ★ NEW

**(a) Purpose.** Occupancy grid + global/local planners producing trajectories.

**(b) Research anchor.** PythonRobotics (A*, D* Lite, DWA, grid_map_lib, move_to_pose).

**(c) Inputs / outputs.**
```python
class World:
    def __init__(self, width, height, resolution): ...
    def set_obstacle(self, x, y): ...
    def is_free(self, x, y) -> bool: ...

class GlobalPlanner:     # A* or D* Lite
    def plan(self, world, start, goal) -> list[tuple]: ...
class LocalPlanner:      # DWA
    def step(self, state, goal, obstacles) -> (v, omega): ...
class Tracker:           # Move-to-Pose / Pure Pursuit
    def control(self, state, target) -> (v, omega): ...
```

**(d) Acceptance criteria.**
- [ ] A* finds path on grid with obstacles
- [ ] D* Lite replans when obstacle added mid-path
- [ ] DWA produces (v, omega) avoiding obstacles
- [ ] Move-to-Pose drives base to target (x,y,θ)
- [ ] `executor.py` chains global→tracker to move start→goal in sim
- [ ] Sim visualizes path (matplotlib PNG, or frames streamed)
- [ ] Works on a default test map (kitchen layout)

**(e) UI.** Robotics pane: grid map canvas with path overlay + live robot pose.

**(f) CLI/API.** `python -m omni robot plan --from 0,0 --to 10,10 --algo astar`.

**(g) Test commands.**
```bash
python -m omni robot plan --from 0,0 --to 10,10 --algo astar
python -m omni robot plan --from 0,0 --to 10,10 --algo dstar_lite
python -m omni robot run "go to the kitchen" --sim
```

**(h) Status.** [ ] todo

---

### 4.24 Robotics: Kinematics + Dynamics (Modern Robotics) ★ NEW

**(a) Purpose.** FK/IK/Jacobians/dynamics for arm manipulation.

**(b) Research anchor.** ModernRobotics `core.py` (50 functions).

**(c) Inputs / outputs.**
```python
class MathLib:   # thin wrapper over modern_robotics
    def fk(self, M, Blist, thetalist) -> np.ndarray: ...        # 4x4 SE(3)
    def ik(self, Blist, M, T, thetalist0, eomg, ev) -> (thetalist, success): ...
    def jacobian(self, Blist, thetalist) -> np.ndarray: ...
    def forward_dynamics(self, ...) -> ddthetalist: ...
    def computed_torque(self, ..., Kp, Ki, Kd) -> taulist: ...
    def joint_trajectory(self, start, end, Tf, N, method=5) -> np.ndarray: ...
```

**(d) Acceptance criteria.**
- [ ] `fk` returns correct end-effector pose for known arm
- [ ] `ik` solves joint angles reaching a target pose (round-trips with fk)
- [ ] `jacobian` shape correct (6×n)
- [ ] `joint_trajectory` returns N waypoints between two configurations
- [ ] Works on example 2-link + UR5 models in `data/robots/`
- [ ] Pure numpy (no heavy deps)

**(e) UI.** Robotics pane → Arm tab: joint sliders → live FK pose; target pose → IK solution.

**(f) CLI/API.** `python -m omni robot fk --arm ur5 --joints 0,0,0,0,0,0`.

**(g) Test commands.**
```bash
python -m omni robot fk --arm two_link --joints 0.1,0.2
python -m omni robot ik --arm two_link --target 0.5,0.5,0
```

**(h) Status.** [ ] todo

---

### 4.25 Robotics: ROS2 Bridge (OMNI_ROS-gated) ★ NEW

**(a) Purpose.** Talk to a real ROS2 stack — publish cmd_vel, subscribe odometry + scan.

**(b) Research anchor.** RDT `agilex_inference.py` RosOperator; awesome-robotics ROS2.

**(c) Inputs / outputs.**
```python
class RosBridge:
    def __init__(self, node_name="omni_robot"): ...
    def publish_cmd_vel(self, v: float, omega: float): ...
    def on_odometry(self, cb): ...        # subscribe /odom
    def on_scan(self, cb): ...            # subscribe /scan
    def spin(self): ...
```

**(d) Acceptance criteria.**
- [ ] Import guarded by `OMNI_ROS=1`; absent → class raises `RosNotAvailable` with install hint
- [ ] When enabled, publishes `geometry_msgs/Twist` on `/cmd_vel`
- [ ] Subscribes `/odom` + `/scan`
- [ ] `executor.py` can target either `RosBridge` or `Simulator` via a backend switch
- [ ] Graceful degradation: no ROS → sim backend auto-selected, warning logged

**(e) UI.** Robotics pane → backend selector: [Simulated ●] [ROS2 ○ disabled].

**(f) CLI/API.** `set OMNI_ROS=1 && python -m omni robot run "go to kitchen"`.

**(g) Test commands.**
```bash
# Without ROS: confirm graceful disable
python -m omni robot run "go to kitchen" --sim
# With ROS2 installed + sourced:
set OMNI_ROS=1 && python -m omni robot ros-check   # prints topics found
```

**(h) Status.** [ ] todo

---

### 4.26 Robotics: RDT Manipulation Policy (OMNI_RDT-gated) ★ NEW

**(a) Purpose.** Skill-phase handoff: encode LLM instruction, step the diffusion policy for 64-action chunks.

**(b) Research anchor.** RDT-1B (`models/rdt_runner.py`, `scripts/agilex_model.py`, `scripts/encode_lang.py`).

**(c) Inputs / outputs.**
```python
class RdtPolicy:
    def __init__(self, checkpoint_path, device="cuda"): ...
    def encode_instruction(self, text: str) -> Tensor: ...   # T5 embedding
    def step(self, proprio, images, text_embeds) -> np.ndarray: ...  # [64, action_dim]
```

**(d) Acceptance criteria.**
- [ ] Import guarded by `OMNI_RDT=1`; absent → raises `RdtNotAvailable` with GPU/checkpoint hint
- [ ] Requires GPU; on CPU-only → refuses with clear message
- [ ] Loads RDT-1B checkpoint from configured path
- [ ] `encode_instruction("pick up the red cup")` returns embedding tensor
- [ ] `step(proprio, images, embeds)` returns [64, action_dim] action chunk
- [ ] Mission executor hands off to RdtPolicy during Manipulate subtask
- [ ] Returns action mask + control frequency metadata
- [ ] Feature-flag default OFF (even with GPU present, requires explicit enable)

**(e) UI.** Robotics pane → Manipulation tab (disabled unless OMNI_RDT=1): instruction box, checkpoint picker, "step" visualize action chunk.

**(f) CLI/API.** `set OMNI_RDT=1 && python -m omni robot rdt-check` · `python -m omni robot run "pick up the red cup" --rdt`.

**(g) Test commands.**
```bash
# Without checkpoint: confirm graceful disable + hint
python -m omni robot run "pick up the red cup" --sim   # classical only
# With checkpoint + GPU:
set OMNI_RDT=1 && python -m omni robot rdt-check
```

**(h) Status.** [ ] todo

---

### 4.27 CLI ★ REVISED

**(a) Purpose.** Full terminal access without frontend.

**(b) Research anchor.** gemini-cli; standard Typer patterns.

**(c) Inputs / outputs.**
```
omni daemon                          # start unified daemon
omni daemon --with-scheduler         # daemon + celery worker + beat
omni worker · omni beat              # standalone celery worker/beat
omni chat "<msg>"                    # one-shot chat
omni profile · omni status           # hardware / providers
omni memory stats                    # memory
omni scan --sol <path>               # contract analysis
omni defi iloss|compare|tvl ...
omni crypto exploits|token-safety|primitives ...
omni jobs list|create|cancel <id>
omni robot parse|run|plan|fk|ik|ros-check|rdt-check ...
```

**(d) Acceptance criteria.**
- [ ] `--help` on root + every subcommand
- [ ] `chat` routes via router, prints response + provider badge
- [ ] `daemon` starts uvicorn, prints URL
- [ ] `worker`/`beat` start Celery
- [ ] `profile`/`status` formatted tables
- [ ] All crypto/robotics/jobs subcommands return formatted output
- [ ] Invalid args → clear error, exit 1
- [ ] `--verbose` shows routing trace

**(e) UI.** N/A (terminal).

**(f) CLI/API.** This IS the CLI.

**(g) Test commands.**
```bash
python -m omni --help
python -m omni robot --help
python -m omni jobs --help
```

**(h) Status.** [ ] todo

---

### 4.28 Frontend: Chat Pane

**(a) Purpose.** Primary interface: stream responses, rate them, see routing/memory badges.

**(b) Research anchor.** Standard chat UI; claude-mem feedback surface.

**(c) Inputs / outputs.** React component `ChatPanel.tsx` over WebSocket.

**(d) Acceptance criteria.**
- [ ] Connects to `ws://localhost:8000/ws` on mount
- [ ] Sends `{type:"chat", messages:[...]}` on submit
- [ ] Renders streamed chunks incrementally
- [ ] Shows "Routed via: Groq" badge per message
- [ ] Shows "📚 N memories injected" when context used
- [ ] Thumbs up/down buttons per assistant message
- [ ] Click → POST /feedback
- [ ] Disconnect → reconnect with backoff
- [ ] Markdown rendered (code blocks, lists)
- [ ] Auto-scroll to bottom on new chunk
- [ ] Loading indicator while waiting for first chunk

**(e) UI.** See §6.

**(f) CLI/API.** N/A (consumes /ws + /feedback).

**(g) Test commands.**
```bash
cd frontend && npm install && npm run dev
# open http://localhost:5173, type a message, expect streamed response
```

**(h) Status.** [ ] todo

---

### 4.29 Frontend: Design Canvas

**(a) Purpose.** Fabric.js canvas for AI-assisted graphic design.

**(b) Research anchor.** open-design (artifact streaming, DESIGN.md schema); spec §4.1.

**(c) Inputs / outputs.** `DesignCanvas.tsx` (Fabric.js) + export hooks.

**(d) Acceptance criteria.**
- [ ] Fabric.js canvas renders (800x600 default)
- [ ] Add text/rect/circle/image tools
- [ | ] Color picker, font selector
- [ ] Export PNG (canvas.toDataURL)
- [ ] Export SVG (fabric toSVG)
- [ ] "AI suggest layout" → sends brief to /v1/chat, renders returned HTML/SVG
- [ ] "AI palette" → generates 5-color palette
- [ ] Auto-resize presets (Instagram 1080x1080, Twitter 1500x500, A4)
- [ ] Undo/redo

**(e) UI.** See §6.

**(f) CLI/API.** Consumes /v1/chat for AI features.

**(g) Test commands.**
```bash
# in browser: switch to Design tab, add shapes, export PNG
```

**(h) Status.** [ ] todo

---

### 4.30 Frontend: Code Editor

**(a) Purpose.** Monaco-based web-dev workbench with live preview.

**(b) Research anchor.** spec §4.2 (split-pane IDE, hot reload); Front-End-Checklist rules.

**(c) Inputs / outputs.** `CodeEditor.tsx` (Monaco) + preview iframe.

**(d) Acceptance criteria.**
- [ ] Monaco editor renders with HTML/CSS/JS syntax highlighting
- [ ] Split pane: editor left, preview right
- [ ] Preview iframe updates on debounced change (300ms)
- [ ] Preview renders combined HTML+CSS+JS
- [ ] "AI fix" button → sends code to /v1/chat, applies suggestion
- [ ] "AI explain" → explanation in tooltip
- [ ] Framework templates: vanilla, React (CDN), Vue (CDN)
- [ ] Download as .zip (JSZip)
- [ ] Console output captured from iframe

**(e) UI.** See §6.

**(f) CLI/API.** Consumes /v1/chat for AI features.

**(g) Test commands.**
```bash
# in browser: switch to Code tab, edit HTML, see live preview
```

**(h) Status.** [ ] todo

---

### 4.31 Frontend: WebRTC Voice

**(a) Purpose.** Capture voice via WebRTC; stream to backend.

**(b) Research anchor.** spec §3 (WebRTC). NOTE: backend STT is a documented gap (§10).

**(c) Inputs / outputs.** `webrtc/voice.ts` captures mic → sends audio frames over WS.

**(d) Acceptance criteria.**
- [ ] Mic permission requested on voice-button click
- [ ] `getUserMedia({audio:true})` captures stream
- [ ] MediaRecorder chunks sent over WS as base64
- [ ] Recording indicator (red dot + timer)
- [ ] Stop button ends recording
- [ ] Backend acknowledges receipt (even if STT is TODO)
- [ ] Graceful error if mic denied
- [ ] Backend STT returns "[voice transcription not yet implemented]"

**(e) UI.** Mic button in Chat pane header.

**(f) CLI/API.** WS message `{type:"voice", audio:"base64..."}`.

**(g) Test commands.**
```bash
# click mic button, allow permission, speak, stop
# expect: indicator + backend ack
```

**(h) Status.** [ ] todo

---

### 4.32 Frontend: WebSocket Client + Modality Switcher

**(a) Purpose.** Single WS connection; switch between Chat/Canvas/Editor/Voice.

**(b) Research anchor.** spec §3 unified interface.

**(c) Inputs / outputs.** `ws/client.ts` + `App.tsx` layout.

**(d) Acceptance criteria.**
- [ ] Single WS connection shared across panes
- [ ] Modality switcher tabs: Chat | Design | Code
- [ ] Active pane visible; others hidden (state preserved)
- [ ] Settings gear opens Provider Status + Hardware profile
- [ ] Responsive (works 1024px+)
- [ ] Connection status indicator (green/red dot)
- [ ] Reconnect on drop (exponential backoff, max 30s)

**(e) UI.** See §6 main layout.

**(f) CLI/API.** N/A.

**(g) Test commands.**
```bash
# open UI, switch between tabs, each renders without error
```

**(h) Status.** [ ] todo

---

### 4.33 Web Frontend: Jobs Panel ★ NEW

**(a) Purpose.** Create/list/cancel continuous-work jobs; view status + logs.

**(b) Research anchor.** n8n workflow UI; Celery Flower; AnythingLLM cron view.

**(c) Inputs / outputs.** `JobsPanel.tsx` over REST + WS.

**(d) Acceptance criteria.**
- [ ] "New Job" form: name, task selector, cron/interval, params JSON
- [ ] Job list with id, name, schedule, status, last-run
- [ ] Cancel button per job
- [ ] Status live-updates via WS job events
- [ ] Click job → detail view with progress + log tail
- [ ] Pause/resume toggle
- [ ] Validation: cron expr valid, params match task schema

**(e) UI.** See §6.5.

**(f) CLI/API.** REST `/jobs/*` + JSON-RPC `job/*`.

**(g) Test commands.**
```bash
# in browser: Jobs tab → create job with interval 10s → watch status flip
```

**(h) Status.** [ ] todo

---

### 4.34 Web Frontend: Robotics Panel ★ NEW

**(a) Purpose.** NL command → mission → live map + state + (optional) RDT control.

**(b) Research anchor.** PythonRobotics viz (matplotlib animation); RDT inference loop.

**(c) Inputs / outputs.** `RoboticsPanel.tsx` over WS + REST.

**(d) Acceptance criteria.**
- [ ] Command box → "Parse" shows MissionPlan
- [ ] "Run" starts mission → state badges update
- [ ] Grid map canvas: obstacles + robot pose + planned path overlay
- [ ] Path drawn as it's planned; robot dot moves along it (sim ticks)
- [ ] Backend selector: Simulated / ROS2 (disabled if OMNI_ROS=0)
- [ ] Arm tab (MathLib): joint sliders → FK pose; target → IK
- [ ] Manipulation tab: disabled unless OMNI_RDT=1
- [ ] Trajectory frames streamed via WS (PNG or JSON points)
- [ ] Mission log panel (events with timestamps)

**(e) UI.** See §6.6.

**(f) CLI/API.** `POST /robot/parse` · `POST /robot/run` · WS `robot/*` events.

**(g) Test commands.**
```bash
# in browser: Robotics tab → "go to kitchen" → parse → run → watch map
```

**(h) Status.** [ ] todo

---

### 4.35 Web Frontend: Crypto Panel

**(a) Purpose.** UI for the crypto suite tabs.

**(b) Research anchor.** spec §4.4.

**(c) Inputs / outputs.** `CryptoPanel.tsx` with sub-tabs.

**(d) Acceptance criteria.**
- [ ] Tabs: Exploits / DeFi / TVL / Audit / Token / Primitives
- [ ] Exploits: searchable table (root_cause/protocol/chain filters)
- [ ] DeFi: IL slider + compare form
- [ ] TVL: stacked bar chart
- [ ] Audit: paste box + Analyze → findings + risk score
- [ ] Token: mint input → scorecard
- [ ] Primitives: search + recommend

**(e) UI.** See §6.7.

**(f) CLI/API.** Crypto REST endpoints + tool registry.

**(g) Test commands.**
```bash
# browser: Crypto tab → each sub-tab renders + functions
```

**(h) Status.** [ ] todo

---

### 4.36 Electron Desktop App ★ NEW

**(a) Purpose.** Native desktop shell wrapping the web UI + tray/menus/notifications/single-instance/autostart. The Codex pattern: Electron app + JSON-RPC daemon.

**(b) Research anchor.** codex `app-server` + `codex-rs/cli/src/desktop_app/{mac,windows}.rs`; standard Electron.

**(c) Inputs / outputs.**
```ts
// main.ts
const win = new BrowserWindow({ webPreferences: { preload, contextIsolation: true } })
win.loadURL(dev ? 'http://localhost:5173' : `file://${dist}/index.html`)

// preload.ts — contextBridge exposes OMNI.* to renderer
contextBridge.exposeInMainWorld('OMNI', {
  daemon: { status: () => ipcRenderer.invoke('daemon:status') },
  jsonrpc: (method, params) => ipcRenderer.invoke('jsonrpc:call', method, params),
  shell: { openExternal: (u) => ipcRenderer.invoke('shell:openExternal', u) },
  tray: { onQuickChat: (cb) => ipcRenderer.on('tray:quickChat', cb) },
  notification: (title, body) => ipcRenderer.invoke('notify', title, body),
})

// ipc/daemon.ts — spawn `omni daemon` as child process; track lifecycle
```

**(d) Acceptance criteria.**
- [ ] `npm run electron:dev` launches Electron loading vite dev server
- [ ] `npm run electron:build` packages via electron-builder (win/mac/linux targets)
- [ ] BrowserWindow loads the SAME React app the web uses
- [ ] Single-instance lock (second launch focuses existing window)
- [ ] System tray icon with menu: Show / Quick Chat / Pause Daemon / Quit
- [ ] Native app menu (File/Edit/View/Window/Help) per platform
- [ ] Native notifications (job completed, mission done, approval request)
- [ ] Deep-links: `omni-assistant://chat/<encoded>` opens + prefills chat
- [ ] Autostart on login (toggleable in Settings)
- [ ] Daemon auto-spawned on app start if not running; managed as child process
- [ ] JSON-RPC proxied via preload IPC ↔ daemon HTTP/WS
- [ ] Clean shutdown: quit signals daemon (if app spawned it)
- [ ] Context isolation ON; no nodeIntegration
- [ ] Works offline (loads bundled dist; daemon may be mock-only)

**(e) UI.** Same as web (it IS the web UI in a window) + native chrome:
```
┌─ OMNI Desktop ──────────────────────────── □ ✕ ┐
│ File  Edit  View  Window  Help                  │ ← native menu
├─────────────────────────────────────────────────┤
│                                                 │
│   (the full web UI: Chat/Design/Code/Jobs/      │
│    Robotics/Crypto tabs)                        │
│                                                 │
├─────────────────────────────────────────────────┤
│ 🟢 daemon: localhost:8000 · 6 jobs · tray ▼    │
└─────────────────────────────────────────────────┘
   ↓ tray icon
┌─ OMNI ────────────┐
│ Show window       │
│ Quick chat…       │
│ Pause daemon      │
│ Quit              │
└───────────────────┘
```

**(f) CLI/API.** `cd electron && npm run electron:dev` · `npm run electron:build`.

**(g) Test commands.**
```bash
cd electron
npm install
npm run electron:dev   # window opens, loads web UI, tray icon visible
# click tray → Quick Chat → window focuses + chat prefill
# trigger a job → native notification appears
```

**(h) Status.** [ ] todo

---

### 4.37 OpenClaw: OMNI-as-MCP-Server ★ NEW (v3)

**(a) Purpose.** Expose OMNI's crypto/security/robotics tools to OpenClaw (and any other MCP client: Claude Code, Codex, etc.) over the standard Model Context Protocol. OMNI becomes a **peer runtime** to OpenClaw — each runs in its own process, they talk over MCP, no code sharing.

**(b) Research anchor.** openclaw-main `src/mcp/` (channel-server, plugin-tools-serve, tools-stdio-server, channel-bridge). The MCP standard itself.

**(c) Inputs / outputs.**
```python
# src/omni/mcp/server.py
class OmniMcpServer:
    """MCP server (stdio) exposing OMNI's tools to peer runtimes."""
    TOOLS = [
        # crypto
        "omni_crypto_exploit_search",        # ExploitDB.search
        "omni_crypto_contract_analyze",      # analyze_contract
        "omni_crypto_defi_iloss",            # iloss
        "omni_crypto_defi_tvl",              # decompose_tvl
        "omni_crypto_token_safety",          # score_token
        "omni_crypto_primitives_recommend",  # recommend
        # robotics
        "omni_robot_parse",                  # CommandParser.parse
        "omni_robot_run",                    # MissionStateMachine.run
        "omni_robot_fk",                     # MathLib.fk
        "omni_robot_ik",                     # MathLib.ik
        "omni_robot_plan",                   # GlobalPlanner.plan
        "omni_robot_status",                 # current mission state
        # continuous work
        "omni_jobs_create",                  # JobStore.create
        "omni_jobs_list",                    # JobStore.list
        "omni_jobs_cancel",                  # JobStore.cancel
    ]
    def run_stdio(self): ...  # blocks, reads JSON-RPC on stdin, writes on stdout
    def run_http(self, host, port): ...  # alternative transport for remote MCP clients
```

**(d) Acceptance criteria.**
- [ ] `python -m omni mcp serve` starts an MCP server (stdio) exposing all `TOOLS`
- [ ] Each tool's input/output schema published via MCP `tools/list`
- [ ] Tool invocation returns deterministic results (uses MockProvider when OMNI_LIVE=0)
- [ ] `omni_crypto_exploit_search` returns ExploitDB rows
- [ ] `omni_crypto_contract_analyze` returns findings + risk_score
- [ ] `omni_robot_parse` returns MissionPlan
- [ ] `omni_robot_run` blocks until mission done, streams state via MCP notifications
- [ ] `omni_jobs_create/list/cancel` hit the same JobStore as REST/JSON-RPC (single source of truth)
- [ ] JSON-RPC errors use MCP-standard error codes (-32601, -32602, -32603, etc.)
- [ ] MCP server is **stateless** w.r.t. peer runtimes (each call is independent); long-running missions use MCP notifications
- [ ] Graceful if a required subsystem (Redis for jobs, ROS for robot_run) is absent
- [ ] `requirements.txt` adds `mcp>=1.0` (official Python SDK)
- [ ] Logs every tool call with: peer-runtime name, tool, params hash, latency

**(e) UI.** N/A (headless). OpenClaw's Control UI shows OMNI tools in its tool palette once configured.

**(f) CLI/API.**
```
python -m omni mcp serve                # stdio (default)
python -m omni mcp serve --http :8001   # HTTP transport
# in OpenClaw config:
#   mcp_servers: { omni: { command: "python", args: ["-m","omni","mcp","serve"] } }
```

**(g) Test commands.**
```bash
# Start OMNI MCP server (stdio)
python -m omni mcp serve &
# Probe with a small Python MCP client:
python -c "
import asyncio
from mcp import ClientSession, StdioServerParameters
async def main():
    p = StdioServerParameters(command='python', args=['-m','omni','mcp','serve'])
    s = ClientSession(p)
    await s.initialize()
    tools = await s.list_tools()
    print([t.name for t in tools])
    r = await s.call_tool('omni_crypto_primitives_recommend', {'task':'password storage'})
    print(r)
asyncio.run(main())
"
# expect: 15+ tools listed, recommendation returns Argon2/scrypt/PBKDF2
```

**(h) Status.** [ ] todo

---

### 4.38 OpenClaw: Plugin Descriptor Compatibility ★ NEW (v3)

**(a) Purpose.** Let OpenClaw discover OMNI's providers/memory modules by mirroring the `openclaw.plugin.json` manifest format. Generated descriptors are not consumed by OpenClaw directly (it loads its own `extensions/*` packages), but they serve as: (a) a documentation of OMNI's surface, (b) a way to publish OMNI capabilities in OpenClaw's plugin format for future install paths, (c) a stable contract if OpenClaw ever grows a Python loader.

**(b) Research anchor.** openclaw-main `extensions/openai/openclaw.plugin.json` (provider pattern) and `extensions/memory-core/openclaw.plugin.json` (memory + dreaming pattern).

**(c) Inputs / outputs.**
```jsonc
// openclaw_plugin/openai.json
{
  "id": "omni-openclaw-bridge",
  "kind": "provider",
  "version": "0.1.0",
  "activation": { "onStartup": true, "ifEnv": "OMNI_OPENCLAW=1" },
  "enabledByDefault": false,
  "providers": ["nvidia_nim","groq","together","fireworks","google_ai",
                 "openrouter","huggingface","replicate","cloudflare"],
  "modelSupport": { "modelPrefixes": ["nvidia/","groq/","together/","fireworks/",
                                       "google/","openrouter/","hf/","replicate/","cf/"] },
  "setup": { "providers": [ ... per-provider env var mappings ... ] },
  "contracts": { "providerCatalog": true, "routerBridge": true }
}

// openclaw_plugin/memory.json
{
  "id": "omni-memory",
  "kind": "memory",
  "version": "0.1.0",
  "contracts": { "tools": ["memory_get","memory_search","memory_add","memory_record_decision"] },
  "dreaming": { "enabled": true, "phases": { "light": { "frequency": "0 3 * * *" }, ... },
                "dedupeSimilarity": 0.82, "recencyHalfLifeDays": 14,
                "promotedSnippetTokens": 400, "storage": { "mode": "both" } }
}
```

**(d) Acceptance criteria.**
- [ ] `python -m omni openclaw export` writes `dist/openclaw-plugin/provider.json` + `memory.json`
- [ ] Schema matches the real openclaw plugin descriptor structure (validated by a simple JSON-schema check)
- [ ] Provider list sourced from `config/providers.yaml` (single source of truth)
- [ ] Memory manifest includes dreaming config
- [ ] Both files are valid JSON, loadable in a JS test (`node -e "JSON.parse(require('fs').readFileSync(...))"`)
- [ ] Documented in `docs/OPENCLAW_INTEGRATION.md` as a future install path

**(e) UI.** N/A.

**(f) CLI/API.** `python -m omni openclaw export [--out dist/openclaw-plugin]`.

**(g) Test commands.**
```bash
python -m omni openclaw export --out dist/openclaw-plugin
node -e "const j=require('./dist/openclaw-plugin/provider.json'); console.log(j.providers.length)"
# expect: 9
```

**(h) Status.** [ ] todo

---

## 5. END-TO-END USER FLOWS

### 5.1 First run (zero config)

```
Precondition: fresh clone, no .env

1. [ ] pip install -e .                              # installs, no errors
2. [ ] python -m omni profile                        # prints hardware + mode
3. [ ] python -m omni status                         # all providers "unconfigured" except mock
4. [ ] python -m omni chat "hello"                   # MockProvider responds
5. [ ] Response includes routing_decision
6. [ ] data/omni.db created with 1 observation
7. [ ] No crash, no network call

PASS when: steps 1-6 all succeed with zero config.
```

### 5.2 Live mode (with keys)

```
Precondition: valid Groq key

1. [ ] set OMNI_LIVE=1
2. [ ] set GROQ_API_KEY=gsk_...
3. [ ] python -m omni chat "write a haiku"
4. [ ] Response from real Groq (not mock)
5. [ ] Provider badge shows "Groq"
6. [ ] Token bucket for Groq decremented
7. [ ] Observation stored with provider="groq"

PASS when: response is from Groq (verify token usage > 0, non-deterministic).
```

### 5.3 Memory loop

```
Precondition: fresh DB

1. [ ] omni chat "always use camelCase for JS variables" → respond
2. [ ] Thumbs-up the response (POST /feedback positive)
3. [ ] data/omni.db: 1 row, feedback="positive"
4. [ ] omni chat "naming convention for javascript"
5. [ ] Router calls enhance_prompt first
6. [ ] Prompt contains <memory> with camelCase note
7. [ ] Response acknowledges camelCase preference
8. [ ] Chat shows "📚 1 memory injected" badge
9. [ ] Thumbs-down a different response
10. [ ] Next similar query → that path deprioritized

PASS when: step 6 prompt contains injected context; step 9 reduces similarity weight.
```

### 5.4 Crypto flow

```
1. [ ] omni crypto exploits --root-cause reentrancy   # list incidents
2. [ ] omni scan --sol examples/Vulnerable.sol        # analyze contract
3. [ ] Report shows reentrancy finding with line + severity
4. [ ] risk_score printed
5. [ ] omni defi iloss 0.3                            # IL calc
6. [ ] omni crypto token-safety <mint>                # token score
7. [ ] omni crypto primitives --recommend "password storage"  # → Argon2

PASS when: all commands return correct, formatted output.
```

### 5.5 Frontend flow

```
Precondition: daemon running (omni daemon), frontend built (npm run dev)

1. [ ] Open http://localhost:5173
2. [ ] Chat pane loads, WS connects (green dot)
3. [ ] Type message → streamed response
4. [ ] Thumbs-up → /feedback called
5. [ ] Switch to Design tab → canvas renders, add shape, export PNG
6. [ ] Switch to Code tab → editor + preview, edit HTML, preview updates
7. [ ] Switch to Jobs tab → see seeded jobs, create new
8. [ ] Switch to Robotics tab → "go to kitchen" → parse → run → map animates
9. [ ] Switch to Crypto tab → each sub-tab renders
10. [ ] Click mic → permission granted → recording indicator
11. [ ] Settings → Provider Status + Hardware + Memory + Robotics + Daemon tabs

PASS when: all tabs functional, no console errors, WS stays connected.
```

### 5.6 Continuous-work flow (multi-day) ★ NEW
```
Precondition: Redis running (docker run -p 6379:6379 redis)

1. [ ] omni worker &  (terminal 1)
2. [ ] omni beat &    (terminal 2)  OR  omni daemon --with-scheduler
3. [ ] omni jobs create --name hourly-scan --task crypto_scan_task --cron "0 * * * *" --params '{"target":"examples/V.sol"}'
4. [ ] Job appears in omni jobs list + UI Jobs panel
5. [ ] At next hour, task runs; status pending→running→success
6. [ ] Result stored; observable in GET /jobs/<id>
7. [ ] Kill daemon + worker; restart; beat resumes schedule from DB
8. [ ] Long task: create a 1-hour sleep task; restart daemon mid-run; confirm resumable/retried
```

### 5.10a OpenClaw peer-runtime flow ★ NEW (v3)
```
Precondition: OpenClaw (or any MCP client) running, OMNI MCP server starts on demand

1. [ ] In OpenClaw config, register OMNI as MCP server:
        mcp_servers: { omni: { command: "python", args: ["-m","omni","mcp","serve"] } }
2. [ ] OpenClaw starts OMNI MCP server as child process (stdio)
3. [ ] OpenClaw calls MCP `tools/list` → expect 15+ OMNI tools enumerated
4. [ ] User in OpenClaw: "find recent reentrancy exploits on Curve"
5. [ ] OpenClaw routes via OMNI → calls `omni_crypto_exploit_search` → returns rows
6. [ ] User: "go to the kitchen"
7. [ ] OpenClaw routes via OMNI → calls `omni_robot_parse` then `omni_robot_run` (sim)
8. [ ] Mission state streamed to OpenClaw via MCP notifications
9. [ ] User: "schedule a daily contract audit on /path/to/Contract.sol"
10. [ ] OpenClaw routes via OMNI → calls `omni_jobs_create` with cron
11. [ ] Job visible in OMNI's Jobs panel (single source of truth)

PASS when: OpenClaw successfully invokes 3+ OMNI tools, sees results, no crash.
```

### 5.7 Robotics flow (simulated) ★ NEW
```
1. [ ] omni robot parse "go to the kitchen and find the red cup" → MissionPlan(2 subtasks)
2. [ ] omni robot run "..." --sim
3. [ ] Mission: idle → navigating (A* plans path on kitchen map) → arrived → manipulating → done
4. [ ] Map PNG saved / frames streamed
5. [ ] Robotics UI shows state badges + animated path
6. [ ] omni robot fk --arm two_link --joints 0.1,0.2 → pose
7. [ ] omni robot ik --arm two_link --target 0.5,0.5,0 → joint angles
```

### 5.8 Robotics flow (real ROS2 + RDT) ★ NEW
```
Precondition: ROS2 installed+sourced, OMNI_ROS=1, RDT checkpoint + GPU, OMNI_RDT=1

1. [ ] omni robot ros-check → prints /odom, /scan, /cmd_vel found
2. [ ] omni robot rdt-check → checkpoint loaded on cuda
3. [ ] omni robot run "go to the kitchen and pick up the red cup"
4. [ ] Nav subtask drives base via /cmd_vel, localizes from /odom+/scan
5. [ ] On arrival, Manipulate subtask hands to RdtPolicy
6. [ ] RdtPolicy.encode_instruction + step → 64-action chunk published to arm
7. [ ] Mission done event → UI + native notification
```

### 5.9 Electron flow ★ NEW
```
1. [ ] cd electron && npm run electron:dev → window opens
2. [ ] Daemon auto-spawned; status bar green
3. [ ] All web tabs functional inside the window
4. [ ] Tray icon → Quick Chat → window focuses + prefilled
5. [ ] Trigger a job → native notification
6. [ ] Close window → minimizes to tray (not quit)
7. [ ] Tray Quit → clean daemon shutdown
8. [ ] Toggle autostart → reboot → app launches on login
```

### 5.10 Rate-limit + fallback flow

```
1. [ ] Set Groq bucket to 0 (consume 30 tokens)
2. [ ] omni chat "hi" with text/low
3. [ ] Router excludes Groq (empty bucket)
4. [ ] Falls back to Cloudflare or Mock
5. [ ] Response still returned (no crash)
6. [ ] Wait 60s → Groq bucket refills
7. [ ] Next request routes to Groq again

PASS when: step 4 fallback works; step 7 Groq recovers.
```

### 5.11 Circuit-breaker flow
```
1. [ ] Force NIM to fail (invalid key + OMNI_LIVE=1)
2. [ ] 5 consecutive failures → breaker OPEN
3. [ ] Router skips NIM
4. [ ] Wait cooldown → HALF_OPEN
5. [ ] Probe request → if still failing, back to OPEN
6. [ ] Fix key → probe succeeds → CLOSED

PASS when: breaker transitions logged; router respects state.
```

---

## 6. UI MOCKUPS

### 6.1 Main layout (6-pane + switcher)
```
┌────────────────────────────────────────────────────────────────────┐
│ ⚡ OMNI-ASSISTANT  [Chat][Design][Code][Jobs][Robotics][Crypto] ⚙️ ●│
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│                    (active pane content)                           │
│                                                                    │
├────────────────────────────────────────────────────────────────────┤
│ 🟢 daemon:8000 · Groq 28/30 · 📚3 · 6 jobs · 🤖 sim · ⚡ mock      │
└────────────────────────────────────────────────────────────────────┘
```

### 6.2 Chat pane

```
┌──────────────────────────────────────────────────────────────────┐
│  Chat                                          📚 3 mem injected │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  You: explain reentrancy                                         │
│                                                                  │
│  🤖 Reentrancy occurs when an external call...                   │
│     [code block with example]                                    │
│                                                                  │
│     👍 👎   · routed via Groq · 234 tok · 1.2s                  │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│  [ Type a message...                              ] [Send] 🎙️   │
└──────────────────────────────────────────────────────────────────┘
```

### 6.3 Design canvas pane

```
┌──────────────────────────────────────────────────────────────────┐
│  Design              [Text][Rect][⊙][img] [🎨 palette] [Export▼]│
├──────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────┐   ┌─────────────────────────────┐ │
│  │                          │   │ AI Tools                    │ │
│  │     [Fabric canvas]      │   │ Brief: [____________]       │ │
│  │                          │   │ [Generate layout]           │ │
│  │                          │   │ [Suggest palette]           │ │
│  │                          │   │                             │ │
│  │                          │   │ Size: [Instagram ▼]         │ │
│  └──────────────────────────┘   └─────────────────────────────┘ │
├──────────────────────────────────────────────────────────────────┤
│  Fill: [#FFF] Font: [Inter▼] Undo ⟲ Redo ⟳                      │
└──────────────────────────────────────────────────────────────────┘
```

### 6.4 Code editor pane

```
┌──────────────────────────────────────────────────────────────────┐
│  Code          [vanilla▼] [React] [Vue]      [AI fix] [AI explain]│
├──────────────────────────────────┬───────────────────────────────┤
│  Editor (Monaco)                 │  Preview                      │
│  ┌────────────────────────────┐  │  ┌─────────────────────────┐  │
│  │ <html>                     │  │  │                         │  │
│  │   <h1>Hello</h1>           │  │  │   Hello                 │  │
│  │ </html>                    │  │  │                         │  │
│  └────────────────────────────┘  │  └─────────────────────────┘  │
├──────────────────────────────────┴───────────────────────────────┤
│  Console: [clear]                                  [Download .zip]│
└──────────────────────────────────────────────────────────────────┘
```

### 6.5 Jobs panel ★ NEW
```
┌─ Continuous Work ──────────────────────────────────┐
│ [+ New Job]                                        │
│ ─────────────────────────────────────────────────  │
│ ID  Name            Schedule      Status   Last    │
│ 12  nightly-curator 0 3 * * *     ● idle   03:00   │
│ 13  scan-curve      */30 * * * *  ● run    14:32   │
│ 14  robot-patrol    every 60s     ◐ retry  —       │
│ ─────────────────────────────────────────────────  │
│ Detail: scan-curve                                 │
│  ├ run #4  success 14:02  230ms                    │
│  ├ run #5  running 14:32  …                        │
│  logs: [tail...]                                   │
│ [Cancel] [Pause] [Resume]                          │
└────────────────────────────────────────────────────┘
```

### 6.6 Robotics panel ★ NEW
```
┌─ Robotics Control Center ──────────────────────────────────────┐
│ Command: [go to the kitchen and find the red cup___] [Parse]  │
│ Plan: 1) NavigateTo(kitchen)  2) Manipulate(red cup, find)    │
│ Backend: (●) Simulated  ( ) ROS2 [disabled: OMNI_ROS=0]       │
│ ──────────────────────────────────────────────────────────── │
│ Mission: [idle]→[navigating●]→arrived→manipulating→done      │
│ ┌──────────────────────────┐  ┌────────────────────────────┐ │
│ │  ░░░░░░░░░░  obstacles   │  │ Arm (MathLib)              │ │
│ │  ░░ S░░░░░░░░  (kitchen) │  │ joints: [0.1][0.2] sliders │ │
│ │  ░░░░ ●robot → path ────→│  │ FK pose: (0.5, 0.5, 0)     │ │
│ │  ░░░░░░░░░░░░░░░░░░░░░░  │  │ target → IK: [solve]       │ │
│ └──────────────────────────┘  │ Manipulation [locked: RDT]  │ │
│                               └────────────────────────────┘ │
│ Mission log:                                                  │
│  14:30 navigating  plan found (12 steps)                      │
│  14:31 arrived     dist 0.05m                                  │
│  14:31 manipulating  handoff → classical (RDT off)            │
└───────────────────────────────────────────────────────────────┘
```

### 6.7 Settings modal (5-tab)

```
┌─ Settings ──────────────────────────────────────────┐
│ [Providers][Hardware][Memory][Robotics][Daemon]    │
│ Provider     Rate    Avail   Health    Breaker      │
│ NVIDIA NIM   10/min   8/10   ● healthy  closed      │
│ Groq        30/min  28/30   ● healthy  closed       │
│ Gemini      15/min   0/15   ◐ limited  closed       │
│ Together     —       —      ○ unconf   —            │
│ Mode: ● Mock (OMNI_LIVE=1 for live)                 │
│ Flags: OMNI_ROS=0  OMNI_RDT=0                       │
│ Daemon: ● running :8000   [Start/Stop] [Autostart☑] │
└─────────────────────────────────────────────────────┘
```

### 6.8 Hardware tab

```
┌─ Hardware Profile ──────────────────────────────────┐
│ CPU cores:    8                                     │
│ RAM:          16.0 GB                               │
│ GPU:          NVIDIA RTX 3060 (12.0 GB VRAM)        │
│ Network:      85 Mbps                               │
│                                                     │
│ Recommended mode: local_first                       │
│ (run mid-size models locally; cloud for specialty)  │
└─────────────────────────────────────────────────────┘
```

### 6.9 Crypto pane

```
┌─ Crypto & Security Wizard ──────────────────────────┐
│ [Exploits] [DeFi] [TVL] [Audit] [Token] [Primitives]│
│                                                     │
│ ── Contract Audit ──                                │
│ ┌─────────────────────────────────────────────────┐ │
│ │ // Paste Solidity                               │ │
│ │ contract Foo { ... }                            │ │
│ └─────────────────────────────────────────────────┘ │
│ [Analyze]                                           │
│                                                     │
│ Findings:                                           │
│  ⚠ HIGH  reentrancy (line 12) — use checks-effects  │
│  ⚠ MED   unchecked math (line 8)                   │
│  ✓ no tx.origin abuse                               │
│                                                     │
│ Risk score: 72/100                                  │
└─────────────────────────────────────────────────────┘
```

---

## 7. MASTER ACCEPTANCE CHECKLIST

> Flat list. Copy into tickets. Track here.

### Infra
- [ ] `pip install -e .` succeeds with no errors
- [ ] `python -m omni --help` lists all subcommands
- [ ] `.env.example` documents all 9 keys + OMNI_LIVE + OMNI_ROS + OMNI_RDT + DB/Redis paths
- [ ] `config/providers.yaml` matches spec §1 rate table
- [ ] `config/routing_matrix.yaml` matches spec §1 routing table
- [ ] `config/jobs.yaml` seeds default Celery beat schedule
- [ ] `config/robotics.yaml` defines example arms + RDT cfg

### Providers
- [ ] MockProvider deterministic + logs routing decision
- [ ] All 9 live adapters subclass ProviderBase
- [ ] Each reads key from env, skips if missing
- [ ] OMNI_LIVE=0 → all return mock
- [ ] 429 → RateLimitHit; 5xx → ProviderError
- [ ] Capabilities declared per spec §1

### Router
- [ ] filter_healthy excludes unhealthy
- [ ] filter_rate_available excludes empty buckets
- [ ] rank_by_capability sorts by match
- [ ] load_balance round-robins top-N
- [ ] Returns mock if none available
- [ ] Routing matrix respected

### Rate-limit
- [ ] TokenBucket consume/refill correct
- [ ] seconds_until_available accurate
- [ ] RateLimitManager integrates with router
- [ ] CircuitBreaker open/half-open/closed transitions
- [ ] HealthMonitor pings + marks degraded
- [ ] /health returns full status

### Memory
- [ ] SQLite observations table + FTS5
- [ ] ChromaDB mirror
- [ ] Dual-write on every interaction
- [ ] Content-hash dedup
- [ ] SearchOrchestrator fan-out + dedup + rerank
- [ ] enhance_prompt injects <memory> context
- [ ] Negative feedback excluded
- [ ] Progressive disclosure token budget
- [ ] Curator filters trivial queries
- [ ] Curator evicts when over limit

### Multimodal
- [ ] 4 processors run parallel
- [ ] Missing modality → zero vector
- [ ] Fusion weighted-sum correct
- [ ] dominant_modality correct

### Hardware
- [ ] CPU/RAM/GPU/VRAM detected
- [ ] Network speed measured (or mocked)
- [ ] Deployment mode thresholds correct

### Crypto
- [ ] ExploitDB loads + searches (root_cause/protocol/chain)
- [ ] 7 root-cause tags supported
- [ ] iloss matches defi.md formula
- [ ] compare returns hodl/stake/farm
- [ ] geckoPrice live + cached fallback
- [ ] getProtocol live + cached fallback
- [ ] TVL 5 buckets decomposed
- [ ] Contract analyzer: reentrancy, overflow, access control, tx.origin
- [ ] Findings have line/severity/suggestion
- [ ] risk_score 0-100
- [ ] Token safety: 4 checks + band
- [ ] Primitives catalog ~40 entries
- [ ] recommend() returns sensible primitives

### Daemon (unified: JSON-RPC + REST + WS)
- [ ] `omni daemon` starts uvicorn :8000
- [ ] JSON-RPC `initialize` returns protocolVersion + capabilities
- [ ] `rpc.discover` lists methods
- [ ] Conversation events stream (token/tool_call/approval/done)
- [ ] POST /v1/chat routes + stores memory
- [ ] POST /v1/chat/stream returns SSE
- [ ] WS /ws streams + handles feedback
- [ ] POST /feedback idempotent
- [ ] GET /health aggregates status
- [ ] GET / serves frontend
- [ ] Startup starts HealthMonitor; shutdown stops cleanly
- [ ] CORS + JSON errors

### Continuous Work (Celery + Redis)
- [ ] celery_app config (broker+backend)
- [ ] worker/beat standalone entry points
- [ ] Jobs persisted to SQLite
- [ ] cron/interval/ETA triggers
- [ ] Multi-hour task completes
- [ ] Retry w/ exp backoff
- [ ] GET /jobs/<id> + JSON-RPC job/status
- [ ] WS job events stream progress
- [ ] Redis down → graceful degrade
- [ ] Cancel terminates running task
- [ ] Resumes across daemon restart

### Robotics
- [ ] NL parser: go-to / find / pick-up
- [ ] Mission state machine transitions
- [ ] A* + D* Lite plan on grid
- [ ] DWA produces (v,ω)
- [ ] Move-to-Pose tracker
- [ ] Executor chains global→tracker
- [ ] FK/IK/Jacobian via modern_robotics
- [ ] Joint trajectory generation
- [ ] OMNI_ROS bridge: cmd_vel/odom/scan
- [ ] OMNI_ROS absent → graceful disable
- [ ] OMNI_RDT policy: encode+step
- [ ] OMNI_RDT absent/GPU-less → graceful disable
- [ ] 2D sim runs end-to-end
- [ ] Trajectory frames streamed

### CLI
- [ ] daemon / worker / beat / chat / profile / status
- [ ] scan / defi / crypto
- [ ] jobs list/create/cancel
- [ ] robot parse/run/plan/fk/ik/ros-check/rdt-check
- [ ] --help on all; --verbose trace

### Web Frontend
- [ ] Vite+React builds
- [ ] WS connects + reconnect
- [ ] Chat streams + markdown + feedback
- [ ] Routing + memory badges
- [ ] Design canvas: Fabric+tools+export
- [ ] Code editor: Monaco+preview+templates
- [ ] Jobs panel: create/list/cancel/status
- [ ] Robotics panel: parse/run/map/arm
- [ ] Crypto panel: all sub-tabs
- [ ] WebRTC mic capture
- [ ] Settings modal: all 5 tabs
- [ ] Modality switcher (6 tabs)

### Electron
- [ ] electron:dev loads web UI
- [ ] electron:build packages win/mac/linux
- [ ] Single-instance lock
- [ ] Tray icon + menu (show/quick-chat/pause/quit)
- [ ] Native app menu per platform
- [ ] Native notifications
- [ ] Deep-links omni-assistant://
- [ ] Autostart toggle
- [ ] Daemon auto-spawn + lifecycle
- [ ] JSON-RPC via preload IPC
- [ ] Context isolation ON; nodeIntegration OFF
- [ ] Works offline (bundled dist)

### OpenClaw (MCP) ★ NEW (v3)
- [ ] `python -m omni mcp serve` exposes 15+ tools via stdio
- [ ] MCP `tools/list` returns full schema
- [ ] All crypto/robotics/jobs tool calls work end-to-end via MCP
- [ ] JSON-RPC error codes match MCP standard (-32601/-32602/-32603)
- [ ] Long-running missions stream state via MCP notifications
- [ ] Works with OpenClaw out of the box (one-line `mcp_servers` config)
- [ ] Works with any generic MCP client (Claude Code, custom)
- [ ] Graceful if Redis/ROS/RDT absent
- [ ] `python -m omni openclaw export` writes valid `provider.json` + `memory.json`
- [ ] Generated descriptors validate against the openclaw plugin schema

### Docs
- [ ] RESEARCH_ANALYSIS.md (40+ files)
- [ ] ROADMAP.md (W1/W2/M1/M2-3)
- [ ] ETHICS.md (crypto+robotics+AI)
- [ ] REVENUE_NOTES.md (plan+risks, no code)
- [ ] OPENCLAW_INTEGRATION.md (MCP server usage, descriptor format, install path)
- [ ] README.md

### Smoke
- [ ] Zero import errors on `python -m omni --help`
- [ ] All §5 flows pass (incl. 5.10a OpenClaw peer-runtime)
- [ ] Web connects to daemon
- [ ] Electron connects to daemon
- [ ] OpenClaw connects to OMNI via MCP

**Total: ~190 checks.**

---

## 8. HANDOFF GUIDE (for any AI or developer)

### Before writing any code

1. **Read §1, §2, §3** of THIS file. Non-negotiable.
2. **Find your feature in §4.** Read its full 8-part spec.
3. **Check §3 architecture map** — know where your file goes and what depends on it.
4. **Read the research anchor** (§4.x.b) — open the named `research/*.md` file for grounding.

### While writing code

5. **Match the signatures in §4.x.c exactly.** Other modules depend on them.
6. **Implement every checkbox in §4.x.d.** Don't skip "trivial" ones.
7. **Use the test commands in §4.x.g** to verify as you go.
8. **Follow surrounding code style** — match naming, idioms, comment density.

### After writing code

9. **Run §4.x.g test commands.** All must pass.
10. **Update §4.x.h status** → `[x]` if verified, `[~]` if partial.
11. **Update §3 architecture map** status for your file(s).
12. **Update relevant §7 checklist items.**
13. **Log in §9 progress table** (date, what changed, status delta).

### Anti-drift rules (CRITICAL)

- **No new feature without a §4 spec block.** If you need something not in §4, ADD a spec block first, get it right, then code.
- **No new file without a §3 entry.** Architecture map stays current.
- **No signature changes without updating §4.x.c AND all dependents.**
- **The 8 locked decisions (§0) are not re-litigable** without explicit user approval.
- **Documented gaps (§10) stay gaps** unless the user explicitly expands scope.
- **Feature flags (OMNI_LIVE / OMNI_ROS / OMNI_RDT) gate heavy/optional subsystems — always implement the graceful-disable path first.**
- **OpenClaw is a peer runtime — do not duplicate its channel system, Control UI, or in-process cron. Surface OMNI capabilities via MCP, not by reimplementing OpenClaw.**

### When stuck

- Check `docs/RESEARCH_ANALYSIS.md` for the relevant research file.
- Check the research anchor named in §4.x.b.
- Check §5 flows for expected end-to-end behavior.
- When truly blocked: mark §4.x.h as `[!]` and log in §9 with the blocker.

### If you are a different AI model continuing this work

- Do NOT "improve" the architecture. Implement what's specified.
- Do NOT add providers/tools/features not in §4.
- Do NOT change mock-by-default, unified-daemon, Celery+Redis, Electron-wraps-web, or robotics-depth decisions.
- Do NOT implement §10 gaps (voice STT, quantization, revenue code) without explicit user scope expansion.
- DO update this file as you complete work — it is the shared brain.

### Subsystem quick-reference (which research folder informs which build)

| Build subsystem | Primary research source(s) |
|---|---|
| Router / providers / rate-limit | `research/9router.md`, `langchain.md`, `ruflo.md`, `browser-use.md` |
| Memory / RAG | `research/claude-mem.md`, `hermes-agent.md`, `ragflow.md` |
| Daemon (JSON-RPC) | `codex-main/codex-rs/app-server-protocol/`, `app-server-daemon/` |
| Continuous work (Celery) | AnythingLLM Bree+p-queue pattern; standard Celery |
| Robotics nav/perception | `PythonRobotics-master/` (PathPlanning, Localization, SLAM, Mapping, MissionPlanning) |
| Robotics math | `ModernRobotics-master/.../modern_robotics/core.py` |
| Robotics ROS bridge | `RoboticsDiffusionTransformer-main/.../scripts/agilex_inference.py` (RosOperator) |
| Robotics manipulation | `RoboticsDiffusionTransformer-main/` (RDT-1B) |
| Crypto suite | `research/DeFiHackLabs.md`, `DefiLlama-Adapters.md`, `defi.md`, `cryptopp.md`, `openssl.md`, `solana-trade-bot.md` |
| Electron shell | `codex-main/codex-rs/cli/src/desktop_app/{mac,windows}.rs` + standard Electron |
| Multimodal | `research/deer-flow.md`, `gemini-cli.md`, spec §3 |
| **OpenClaw MCP integration (v3)** | `openclaw-main/src/mcp/` (channel-server, plugin-tools-serve, tools-stdio-server), `openclaw-main/extensions/openai/openclaw.plugin.json` (provider descriptor), `openclaw-main/extensions/memory-core/openclaw.plugin.json` (memory + dreaming) |

---

## 9. PROGRESS LOG

| Date | Step | What changed | Status delta |
|------|------|--------------|--------------|
| 2026-06-20 | 0 | MASTER_TEST_PLAN.md v1 created | plan v1 written |
| 2026-06-20 | 0b | EXPANDED v2: Electron + Robotics (PythonRobotics + ModernRobotics + ROS2 + RDT) + Celery/Redis continuous work + Unified JSON-RPC daemon. 6 decisions locked. ~90 files. ~170 checks. | plan v2 written |
| 2026-06-20 | 0c | EXPANDED v3: +OpenClaw peer-runtime via MCP server (15+ tools) + openclaw.plugin.json descriptor exporter. 8 decisions locked. ~95 files. ~190 checks. | plan v3 written |

(Append rows as work progresses. Newest at bottom.)

---

## 10. KNOWN GAPS & EXPLICIT NON-GOALS

Deliberately not built. Stubs/interfaces only, with TODOs. Do not implement without explicit user scope expansion.

| Gap | Reason | Stub |
|-----|--------|------|
| **Voice/audio backend STT/TTS** | No Whisper/speech research in corpus | Frontend captures audio; daemon acks with "[STT not implemented]" |
| **ONNX/GGML/TensorRT quantized inference (spec §5)** | No quantization research | Profiler detects HW; local-quant exec TODO; only Ollama/LM Studio HTTP endpoints wired |
| **Revenue §6.3 "sell anonymized usage patterns"** | Re-identification/privacy risk | `docs/REVENUE_NOTES.md`; no code |
| **Revenue §6.3 "0.1% crypto trade fee"** | Money-transmitter licensing | `docs/REVENUE_NOTES.md`; no code |
| **Live trading / MEV / sniper execution** | Market-manipulation risk | Solana bot research used ONLY for token-safety scoring + anti-pattern docs in `docs/ETHICS.md` |

### Robotics-specific caveats (these ARE in scope, but with flags)

- **RDT-1B requires**: GPU + 1B checkpoint download + heavy deps (torch, diffusers, transformers, deepspeed). Default OFF via `OMNI_RDT=1` gate. Without it, manipulation subtask runs classical IK only (or logs "policy unavailable").
- **ROS2 bridge requires**: ROS2 install + sourced environment. Default OFF via `OMNI_ROS=1`. Without it, robotics runs in the 2D simulator.
- **RDT is not a navigator**: pair with PythonRobotics for global nav (already in the plan).
- **RDT predicts for a fixed embodiment**: a fine-tuned checkpoint per robot is needed for real deployment; v1 ships the integration + AgileX reference mapping only.

### Research-grounding notes

- **`ECC.md` is mislabeled** — "Everything Claude Code" (AI-agent harness), NOT elliptic-curve crypto. Do not use as crypto reference.
- **Codex is a Rust CLI + JSON-RPC daemon**, not an Electron app in this repo. The shipped Codex desktop app is separate; we lift the **architecture pattern** (daemon + protocol + desktop_app launcher), not the code.
- **Best anchor files per subsystem** (see `docs/RESEARCH_ANALYSIS.md` for full):
  - Router: `research/9router.md`, `langchain.md`, `ruflo.md`
  - Rate-limit: `research/9router.md`, `browser-use.md`
  - Memory: `research/claude-mem.md`, `hermes-agent.md`, `ragflow.md`
  - Crypto: `research/DeFiHackLabs.md`, `DefiLlama-Adapters.md`, `defi.md`, `cryptopp.md`, `openssl.md`, `solana-trade-bot.md`
  - Robotics nav: `../PythonRobotics-master/PathPlanning/`, `Localization/`, `MissionPlanning/`
  - Robotics math: `../ModernRobotics-master/.../modern_robotics/core.py`
  - Robotics RDT: `../RoboticsDiffusionTransformer-main/models/rdt_runner.py`, `scripts/agilex_model.py`
  - Daemon: `../codex-main/codex-rs/app-server-protocol/`, `app-server-daemon/`
  - Electron pattern: `../codex-main/codex-rs/cli/src/desktop_app/{mac,windows}.rs`
  - OpenClaw MCP server: `../openclaw-main/openclaw-main/src/mcp/` (`channel-server.ts`, `plugin-tools-serve.ts`, `tools-stdio-server.ts`, `channel-bridge.ts`)
  - OpenClaw plugin descriptors: `../openclaw-main/openclaw-main/extensions/openai/openclaw.plugin.json` (provider), `../openclaw-main/openclaw-main/extensions/memory-core/openclaw.plugin.json` (memory + dreaming)

---

*End of MASTER_TEST_PLAN.md v2. Single source of truth. Keep current.*
