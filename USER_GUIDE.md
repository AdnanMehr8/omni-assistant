# USER GUIDE — OMNI-ASSISTANT v0.1

> This is the user-facing guide. If you cloned this repo and want to USE
> the project, start here. (For the engineering spec, see `MASTER_TEST_PLAN.md`.)

---

## 0. What is OMNI-ASSISTANT?

A **multi-modal, multi-provider AI assistant** you run on your own machine.
It does:

- **Chat** with 9 free-tier LLM providers (NVIDIA NIM, Groq, Together, Fireworks, Google AI, OpenRouter, Hugging Face, Replicate, Cloudflare) — and **falls back to a deterministic Mock** so it always works without keys.
- **Codex-style Chat tab** — 4 collaboration modes (Default / Plan / Execute / Pair Programming), 30+ slash commands (`/new`, `/resume`, `/plan`, `/skills`, `/theme`, …), fuzzy `@`-mentions, approval-gated tool calls, thread picker with resume / fork / archive, status footer.
- **VSCode-style Code tab** — full workbench (TitleBar, ActivityBar, Sidebar, EditorArea, Panel, AuxiliaryBar, StatusBar) with multi-tab Monaco editor, side-by-side diff editor, integrated xterm.js terminal, ripgrep-style search, settings, and an embedded mini Codex chat in the auxiliary bar.
- **Agent runtime** — 31 REST + JSON-RPC endpoints powering the Chat and Code tabs: filesystem read/write/patch/list/search/fuzzy (gitignore-aware), shell exec with WS streaming + per-thread approval gate + persistent rules, threads + messages, skills, modes, watchdog-based filesystem watcher.
- **Crypto & Security** — DeFi analytics, 725-exploit catalog, contract analyzer, token-safety scorer, crypto-primitive recommender.
- **Robotics Control Center** — plan + simulate "go to the kitchen and find the red cup" with A*, D* Lite, DWA, FK/IK; optionally drive a real ROS2 robot and a GPU-backed RDT-1B manipulation policy.
- **Continuous Work** — schedule cron jobs that run for days/months, persist across daemon restarts (Celery + Redis).
- **Three UIs** — CLI, React/Vite web frontend, and a native Electron desktop app with system tray.
- **OpenClaw peer runtime** — surface crypto/robotics/agent tools to OpenClaw over the Model Context Protocol.

---

## 1. Prerequisites

| Requirement | Version | Why |
|---|---|---|
| Python | 3.11+ (3.14 tested) | The whole backend |
| Node.js | 18+ (20+ for Electron) | Frontend + Electron dev |
| Redis | 6+ (optional) | For `omni worker` / `omni beat` (continuous work) |
| CUDA GPU (optional) | any recent | For OMNI_RDT=1 robotics (RDT-1B manipulation) |
| ROS2 (optional) | any recent | For OMNI_ROS=1 hardware robotics |

Everything is **optional** except Python. With Python alone you can:

- chat (mock mode)
- run all crypto tools
- run the simulator robotics flow
- serve the web UI
- use the MCP server

The only "heavy" dep in the default install is `mcp` (the official MCP SDK) and `fastapi` (the daemon). No torch, no chromadb, no celery at the default install level — those are `extras` (`pip install omni-assistant[memory,work]`).

---

## 2. Install (one command)

```bash
cd omni-assistant
pip install -e .
```

Optional extras (pick what you need; the `[ros]` extra requires a real ROS2
install and will **fail on plain Windows** because `rclpy` has no official
PyPI wheel there):

```bash
# Memory (Chroma + sentence-transformers) + background workers (Celery/Redis)
pip install -e ".[memory,work]"

# RDT-1B manipulation policy (heavy; needs ~2 GB checkpoint + GPU)
pip install -e ".[rdt]"

# Robotics ROS2 bridge — Linux + ROS2 install only (skip on Windows).
# pip install -e ".[ros]"
```

If you accidentally include `[ros]` on Windows you'll see
`ERROR: Could not find a version that satisfies the requirement rclpy>=3.0`.
That's expected — drop `[ros]` and continue; the robot subsystem still works
in `--sim` mode without it.

Verify:

```bash
python -m omni --help
# expect: 14 subcommands listed (chat, daemon, worker, beat, profile, status, memory, scan, defi, crypto, jobs, robot, mcp, openclaw)
python -m omni --config
# expect: a table of resolved config (DB paths, flags, ports)
```

### 2.1 Mock mode vs. live mode

`OMNI_LIVE` (set in `.env`) decides whether the router actually calls a real
LLM provider. **Default is `OMNI_LIVE=0` (mock mode)** — every `omni chat`
hits the deterministic `MockProvider`, so you always get an answer and never
hit a rate limit.

> **Important:** Even with `OMNI_LIVE=0`, if a provider's API key is present
> in `.env` (e.g. `NVIDIA_NIM_API_KEY=nvapi-…`) the router used to still pick
> that provider and surface raw 4xx/5xx errors. The router now strictly honors
> `OMNI_LIVE=0` — *only* the Mock provider is eligible — so you can keep keys
> in `.env` for documentation without breaking mock-mode workflows.

To turn on real providers:

```bash
# .env
OMNI_LIVE=1
GROQ_API_KEY=gsk_...          # any subset is fine
NVIDIA_NIM_API_KEY=nvapi-...  # OMNI picks the best fit per capability
```

Then re-run `python -m omni chat "..."` and the router will dial the real
provider that matches the requested capability (NVIDIA NIM for code, Groq
for quick chat, Google AI for vision, etc.).

---

## 3. Your first 5 minutes (zero keys, zero network)

### 3.1 Chat in mock mode

```bash
python -m omni chat "explain reentrancy"
# expect: a multi-line reentrancy explanation, ending with tokens: in=N out=M latency=0ms
```

Try a few:

```bash
python -m omni chat "what is a flashloan"
python -m omni chat "compute IL for ratio 0.3"
python -m omni chat "go to the kitchen"
```

### 3.2 Crypto tools (no network needed)

```bash
# Find every reentrancy incident in the seeded 20-row DeFiHackLabs catalog.
python -m omni crypto exploits --root-cause reentrancy

# Impermanent loss at 50% down (ratio 0.5).
python -m omni defi iloss 0.5

# Recommend a password-storage KDF.
python -m omni crypto primitives --recommend "password storage"

# Static-analyze a vulnerable Solidity contract.
python -m omni scan --sol data/examples/Vulnerable.sol
```

### 3.3 Robotics simulator (no ROS, no GPU)

```bash
# Parse a natural-language mission.
python -m omni robot parse "go to the kitchen and find the red cup"
# expect: JSON with subtasks: [NavigateTo(kitchen), Manipulate(red cup, find)]

# Run the mission in the 2D simulator.
python -m omni robot run "go to the kitchen and find the red cup" --sim

# Forward kinematics on the two-link arm.
python -m omni robot fk --arm two_link --joints 0.1,0.2

# Inverse kinematics.
python -m omni robot ik --arm two_link --target 1.0,0.5,0
```

### 3.4 Provider status + hardware profile

```bash
python -m omni status
# expect: 10 rows (9 providers + Mock) with rate, available, health, breaker

python -m omni profile
# expect: CPU / RAM / GPU / Network table + a recommended deployment mode
```

### 3.5 Continuous work — no Redis? OK.

```bash
# Without Redis, the CLI still works (JobStore is SQLite).
python -m omni jobs create --name test --task omni.work.tasks.debug_task --interval 10
python -m omni jobs list
python -m omni jobs cancel <id>
```

---

## 4. Start the unified daemon (HTTP + WS + JSON-RPC)

```bash
python -m omni daemon
# expect: "OMNI daemon http://127.0.0.1:8000  scheduler=False"
```

You can also override the bind address and port (handy for the Electron
shell when 8000 is already taken, or when you want a second daemon on a
different port for A/B-testing):

```bash
python -m omni daemon --host 0.0.0.0 --port 8765
```

Open a second terminal and try the API:

```bash
# REST: health check.
curl http://127.0.0.1:8000/health

# REST: chat (writes to memory, returns a real message_id for feedback).
curl -X POST http://127.0.0.1:8000/v1/chat \
     -H "Content-Type: application/json" \
     -d '{"messages":[{"role":"user","content":"hello"}]}'

# REST: deterministic impermanent loss (no LLM).
curl 'http://127.0.0.1:8000/crypto/defi/iloss?ratio=0.5'

# REST: deterministic token-safety scoring (no LLM).
curl -X POST http://127.0.0.1:8000/crypto/token-safety \
     -H "Content-Type: application/json" \
     -d '{"mint_info":{"mint_authority":null,"freeze_authority":null,"lp_burned":true,"supply_locked":true}}'

# REST: crypto-primitive recommender (no LLM).
curl 'http://127.0.0.1:8000/crypto/primitives?task=password%20storage'

# REST: real forward kinematics on the 2-link arm (no LLM).
curl -X POST http://127.0.0.1:8000/robot/fk \
     -H "Content-Type: application/json" \
     -d '{"arm":"two_link","joints":[0,0]}'

# REST: path planning on the kitchen grid.
curl -X POST http://127.0.0.1:8000/robot/plan \
     -H "Content-Type: application/json" \
     -d '{"from":[1,1],"to":[1,2],"algo":"astar"}'

# JSON-RPC: discover the protocol.
curl -X POST http://127.0.0.1:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}'

# JSON-RPC: search the exploit catalog.
curl -X POST http://127.0.0.1:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":2,"method":"crypto/exploits_search","params":{"root_cause":"reentrancy"}}'

# JSON-RPC: parse + run a robot mission.
curl -X POST http://127.0.0.1:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":3,"method":"robot/run","params":{"text":"go to the kitchen","sim":true}}'

# JSON-RPC: real FK over JSON-RPC (no LLM round-trip).
curl -X POST http://127.0.0.1:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":4,"method":"robot/fk","params":{"arm":"two_link","joints":[0,0]}}'

# JSON-RPC: deterministic IL.
curl -X POST http://127.0.0.1:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","id":5,"method":"crypto/defi_iloss","params":{"ratio":0.5}}'
```

Stop the daemon with `Ctrl-C`.

To also start Celery worker + beat inside the same process (needs Redis running):

```bash
# In one terminal:
docker run -d --rm -p 6379:6379 redis:7
# In another:
python -m omni daemon --with-scheduler
```

---

## 5. Open the React web UI

```bash
# Terminal 1
python -m omni daemon
# Terminal 2
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

The Vite dev server proxies `/v1`, `/ws`, `/rpc`, `/jobs`, `/health`, `/feedback`, `/robot`, `/crypto` to the daemon on :8000. You should see:

- A 7-tab top bar: **Chat / Design / Code / Jobs / Robotics / Crypto / ⚙ Settings**.
- The status bar showing `daemon:8000`, provider status, and deployment mode.
- The Chat pane with a working WebSocket stream (no manual refresh needed).

### 5.1 What to try in each pane

- **Chat (Codex-style):** type anything; the assistant bubble streams over WebSocket and gets a real `message_id` (the persisted memory row's content hash). Press <kbd>/</kbd> for the slash-command palette (`/new`, `/plan`, `/skills`, `/theme`, …), <kbd>@</kbd> for fuzzy file mentions, <kbd>/resume</kbd> to pick a previous thread. Switch collaboration mode from the header dropdown (Default / Plan / Execute / Pair Programming). Approvals show as a modal overlay before any shell command runs.
- **Code (VSCode-style):** a full workbench — TitleBar, ActivityBar (Explorer / Search / SCM / Run / Extensions / Chat / Agents / Settings), multi-tab Monaco editor with side-by-side diff, integrated xterm.js terminal (writes go through the daemon's approval-gated exec), output + problems panels, status bar with Omni-mode indicator. Toggle the auxiliary mini-chat on the right via the title-bar icon.
- **Design:** add text/rect/circle shapes, click "Suggest palette" to call the LLM, export PNG.
- **Jobs:** create a job with cron `*/1 * * * *`, watch its status flip when the next minute rolls. The panel reads both `interval_sec` (current backend) and `interval_s` (older schema) so either server version is rendered correctly.
- **Robotics:** the "FK" button calls `/robot/fk` directly (no LLM round-trip) and renders the resulting 4×4 SE(3) matrix; "Parse" uses `/robot/parse`; "Run (sim)" uses `/robot/run`. The "Plan" form posts to `/robot/plan` with the chosen `from`/`to` and an A* / D* Lite selector.
- **Crypto:** every tab uses deterministic math — no LLM round-trip:
  - **Exploits:** `/crypto/exploits` filtered by root cause / protocol / chain.
  - **Defi IL:** `/crypto/defi/iloss?ratio=…` slider-driven.
  - **Audit:** `/crypto/scan` with the bundled `Vulnerable.sol` — risk score is now **88/100** (was 68/100 before the `.call{value:..}("")` regex landed).
  - **Token:** `/crypto/token-safety` POSTs `mint_info` JSON, returns the 4-check breakdown + band.
  - **Primitives:** `/crypto/primitives?task=…` returns a structured list (name, category, notes).
- **Settings:** watch provider status auto-refresh every 5 seconds.

### 5.2 Chat tab — slash commands

The Chat tab is a 1:1 replica of Codex's TUI. Type `/` in the composer to open the command palette:

| Category | Commands |
|---|---|
| **Thread** | `/new`, `/resume`, `/fork`, `/archive`, `/delete`, `/rename`, `/list` |
| **Mode**    | `/mode`, `/plan`, `/execute`, `/pair` |
| **Model**   | `/model` (placeholder — opens picker) |
| **Tools**   | `/compact`, `/clear`, `/copy`, `/diff`, `/raw`, `/mention` |
| **Skills**  | `/skills`, plus one `/<skill-name>` per loaded skill |
| **MCP / Hooks / Plugins** | `/mcp`, `/hooks`, `/plugins` (placeholder UIs) |
| **UI**      | `/theme`, `/statusline`, `/status`, `/usage` |
| **Help**    | `/help`, `/feedback`, `/quit` |

Press <kbd>Tab</kbd> or <kbd>Enter</kbd> to insert/run. The fuzzy filter scores prefix matches, substring matches, and description matches.

### 5.3 Chat tab — collaboration modes

| Mode | Behaviour |
|---|---|
| `default`           | Balanced coding assistant; ask before destructive ops. |
| `execute`           | States its assumptions up front and acts. |
| `plan`              | Forces a 3-phase `<proposed_plan>` (Ground / Intent / Implementation) before any tool use. |
| `pair_programming`  | Small, frequent edits + reviews. |

Switch from the header dropdown, or via `/plan`, `/execute`, `/pair`. The mode pill in the chat footer (and the Code-tab status bar) shows the current mode.

### 5.4 Code tab — VSCode-like workbench

- **TitleBar:** menu shortcuts (File / Edit / View / Run / Help), workspace path, command-palette / auxiliary toggles.
- **ActivityBar (left rail):** Explorer, Search, Source Control, Run & Debug, Extensions, Chat, Agents, Settings.
- **Sidebar:** one ViewPane at a time — Explorer with gitignore-aware tree + fuzzy filter, Search with ripgrep-style query/replace, SCM that shells out to `git` over the agent exec, Settings with theme + approval-policy toggles, Agents listing loaded skills / pending approvals / running execs.
- **Editor area:** Monaco tab strip with dirty indicator + close button; multi-tab navigation; side-by-side Monaco `DiffEditor` is mounted when a diff pair is set.
- **Panel:** Terminal (xterm.js — sends each line through `POST /v1/agent/exec` with the approval gate), Output (live exec events), Problems (tool-call errors).
- **Auxiliary bar:** mini Codex chat (right side) — share state with the main Chat tab.
- **Status bar:** workspace root · language · line/col · encoding · Omni mode · running execs · pending approvals.

Keyboard shortcuts in the Electron shell: `Ctrl+B` toggles the sidebar, `Ctrl+\`` toggles the terminal, `Ctrl+Shift+P` opens the command palette (placeholder UI — extend `frontend/src/code/Workbench.tsx` to wire your own commands).

### 5.5 Agent runtime — REST + JSON-RPC

The new `/v1/agent/*` REST surface and matching JSON-RPC methods (`agent/*`) give the frontend full file/shell access. Every shell exec passes through the approval queue (`omni/agent/approvals.py`); persisted rules auto-allow matching future calls.

```bash
# Trusted root (defaults to ./workspace)
echo 'OMNI_AGENT_ROOT=workspace' >> .env

# Filesystem
curl -X POST http://127.0.0.1:8000/v1/agent/fs/list \
     -H 'Content-Type: application/json' -d '{"max_depth":4}'
curl -X POST http://127.0.0.1:8000/v1/agent/fs/read \
     -H 'Content-Type: application/json' -d '{"path":"README.md"}'
curl -X POST http://127.0.0.1:8000/v1/agent/fs/write \
     -H 'Content-Type: application/json' -d '{"path":"hello.txt","content":"hi\n"}'
curl -X POST http://127.0.0.1:8000/v1/agent/fs/apply_patch \
     -H 'Content-Type: application/json' -d '{"path":"hello.txt","unified_diff":"--- a/hello.txt\n+++ b/hello.txt\n@@ -1,1 +1,1 @@\n-hi\n+hi!\n"}'
curl -X POST http://127.0.0.1:8000/v1/agent/fs/search \
     -H 'Content-Type: application/json' -d '{"query":"TODO","regex":false}'
curl -X POST http://127.0.0.1:8000/v1/agent/fs/fuzzy \
     -H 'Content-Type: application/json' -d '{"query":"READ","k":10}'

# Exec (streams chunks back over WS as `exec/chunk` events)
curl -X POST http://127.0.0.1:8000/v1/agent/exec \
     -H 'Content-Type: application/json' -d '{"command":"echo hello","cwd":".","timeout_s":30}'

# Approvals
curl -X POST http://127.0.0.1:8000/v1/agent/approval/request \
     -H 'Content-Type: application/json' -d '{"kind":"exec","payload":{"command":"rm -rf build"}}'
# Returns {"id": "abc123", "decision": "pending", ...} — broadcast over /ws as approval/requested.

# Threads + messages
curl -X POST http://127.0.0.1:8000/v1/agent/thread/start \
     -H 'Content-Type: application/json' -d '{"name":"crypto research","mode":"plan"}'
curl -X POST http://127.0.0.1:8000/v1/agent/thread/THREAD_ID/mode \
     -H 'Content-Type: application/json' -d '{"mode":"execute"}'

# Skills + modes
curl http://127.0.0.1:8000/v1/agent/skill/list
curl http://127.0.0.1:8000/v1/agent/mode/list

# Watcher (no-op without watchdog installed)
curl -X POST http://127.0.0.1:8000/v1/agent/watch/start \
     -H 'Content-Type: application/json' -d '{"thread_id":"THREAD_ID"}'
```

Security: every path is resolved through `_resolve_under_root` and rejected if it escapes `OMNI_AGENT_ROOT` (`AgentSecurityError` → HTTP 403).

---

## 6. Run the Electron desktop app

```bash
cd electron
npm install
npm run dev
```

The Electron shell:
- Spawns `python -m omni daemon` as a child process if one isn't already running on :8000.
- Loads the same React UI in a `BrowserWindow`.
- Adds a **system tray** (if you have an icon at `electron/assets/tray.png`).
- Adds a native **application menu** (File / Edit / View / Window / Help).
- Adds **notifications** (jobs completed, mission done, etc.).
- Adds a `omni-assistant://` **deep-link** protocol.

To package a real installer (needs Electron icon files at `electron/assets/icon.{ico,icns,png}`):

```bash
cd electron
npm run build
# → dist-electron/{name}-{ver}.{exe,dmg,AppImage}
```

---

## 7. Use OMNI as an MCP peer to OpenClaw

OMNI surfaces 15+ tools (crypto, robotics, jobs) over MCP. OpenClaw can
launch it as a stdio child:

```yaml
# openclaw config
mcp_servers:
  omni:
    command: python
    args: ["-m", "omni", "mcp", "serve"]
```

Or run it manually:

```bash
python -m omni mcp serve
# then in a separate terminal:
python -c "
import asyncio
from mcp import ClientSession, StdioServerParameters
async def main():
    p = StdioServerParameters(command='python', args=['-m','omni','mcp','serve'])
    s = ClientSession(p)
    await s.initialize()
    tools = await s.list_tools()
    print([t.name for t in tools])
asyncio.run(main())
"
```

Export OpenClaw-compatible plugin descriptors:

```bash
python -m omni openclaw export --out dist/openclaw-plugin
# → dist/openclaw-plugin/provider.json
# → dist/openclaw-plugin/memory.json
```

---

## 8. Use real LLM providers (live mode)

1. Get a free API key from one or more providers (e.g. https://console.groq.com).
2. Copy `.env.example` → `.env` and set:
   ```
   OMNI_LIVE=1
   GROQ_API_KEY=gsk_...
   ```
3. Run:
   ```bash
   python -m omni chat "write a haiku about distributed systems"
   ```
4. The router will pick Groq (your key) over the Mock and you'll see the real response in <1 second.

The router is **capability-based**: code-gen goes to NVIDIA NIM, fast chat
goes to Groq, vision goes to Google AI, etc. The order is in
`config/routing_matrix.yaml` — edit it to taste.

---

## 9. Run a real robot

This requires a real Ubuntu/ROS2 install. The flow:

1. **Install ROS2** (Humble/Iron) and source the underlay.
2. **Set `OMNI_ROS=1`** in `.env`.
3. **Verify the bridge:**
   ```bash
   python -m omni robot ros-check
   # expect: "ROS: enabled, rclpy available"
   ```
4. **Run a mission** on a real base:
   ```bash
   python -m omni robot run "go to the kitchen" --sim   # safe sim first
   # then with real ROS:
   python -m omni robot run "go to the kitchen"
   ```
5. For manipulation, train or download an RDT-1B checkpoint, set
   `OMNI_RDT=1` + `RDT_CHECKPOINT_PATH=/path/to/rdt-1b.pt`, and run with
   `--rdt`.

See `docs/OPENCLAW_INTEGRATION.md`, `docs/ETHICS.md` (robotics section),
and `MASTER_TEST_PLAN.md` §4.22–4.26 for the full contract.

---

## 10. Recurring / multi-day jobs

```bash
# Terminal 1
docker run -d --rm -p 6379:6379 redis:7
# Terminal 2
python -m omni worker      # Celery worker
# Terminal 3
python -m omni beat        # Celery scheduler

# Create a job (CLI or REST or JSON-RPC).
python -m omni jobs create \
    --name hourly-scan \
    --task omni.work.tasks.crypto_scan_task \
    --cron "0 * * * *" \
    --params '{"contract_path": "data/examples/Vulnerable.sol"}'

python -m omni jobs list
```

The worker pool is configurable: `python -m omni worker --concurrency 4`.

For Redis-down resilience, see `MASTER_TEST_PLAN.md` §4.20 — the daemon
degrades gracefully (jobs feature unavailable, REST still serves).

---

## 10.5 Deterministic endpoints (no LLM round-trip)

The following REST + JSON-RPC methods run **pure math** against real
ground-truth sources (Modern Robotics, DeFiHackLabs exploit catalog,
cryptopp/openssl primitive catalog, etc.) — no LLM is invoked. They're
the right thing to call when you want a deterministic, auditable result.

| Surface | Method | Purpose |
|---|---|---|
| REST | `POST /robot/fk` | Forward kinematics on the 2-link / UR5e arm. |
| REST | `POST /robot/ik` | Newton-Raphson IK in the body frame. |
| REST | `POST /robot/plan` | A* / D* Lite path planning on the kitchen grid. |
| REST | `GET  /crypto/defi/iloss?ratio=…` | Impermanent loss at a constant-product ratio. |
| REST | `GET  /crypto/defi/tvl?protocol=…` | DefiLlama-style TVL bucket decomposition. |
| REST | `POST /crypto/token-safety` | Score a Solana token on the 4 mint-authority checks. |
| REST | `GET  /crypto/primitives?task=…` | Recommend crypto primitives from the 30-entry catalog. |
| REST | `GET  /crypto/exploits` | Search the 20-row DeFiHackLabs exploit catalog. |
| REST | `POST /crypto/scan` | Static-analyze a Solidity contract (4 rules: reentrancy, unchecked math, missing access control, tx.origin). |
| JSON-RPC | `robot/fk`, `robot/ik`, `robot/plan` | Same as the REST counterparts, for OpenClaw and the Electron shell. |
| JSON-RPC | `crypto/defi_iloss`, `crypto/defi_tvl`, `crypto/token_safety`, `crypto/primitives_recommend` | Same. |

### Message id + memory round-trip (Sprint 1.9 / 1.10)

Both `/v1/chat` (REST) and `/ws` (WebSocket) now:

1. Persist the Q/A pair to memory *before* sending back the `done` event.
2. Return the **real `message_id`** — the `content_hash` of the persisted
   memory row, **not** a random UUID. The frontend adopts this id on the
   assistant bubble, so `POST /feedback {message_id, positive}` actually
   finds the row and updates its `feedback` column.

Both transports also preserve your **multi-turn chat history**. Only the
**last user turn** receives the `<memory>…</memory>` augmentation; earlier
turns (assistant, system, prior user) are passed through verbatim. The
LLM sees the full conversation, not just the augmented last prompt.

```bash
# Multi-turn chat — the assistant sees all three messages.
curl -s -X POST http://127.0.0.1:8000/v1/chat \
     -H 'Content-Type: application/json' \
     -d '{
       "messages":[
         {"role":"user","content":"what is a flashloan?"},
         {"role":"assistant","content":"a flashloan is an uncollateralized loan that must be repaid in the same tx"},
         {"role":"user","content":"and reentrancy?"}
       ]
     }' | python -m json.tool
# expect: "text" answer that references the flashloan context
```

---

## 11. Run the test suite + smoke check

### 11.1 Pytest (fast, no daemon)

```bash
cd omni-assistant
pip install -e ".[memory]"
python -m pytest tests/ -v
# expect: 16 passed (5 test files covering crypto, robotics, memory)
```

The test suite writes to a per-test temp directory (`OMNI_HOME`) so it
never clobbers your real `data/omni.db`. It is what CI runs — see
`.github/workflows/ci.yml`.

### 11.2 Smoke (end-to-end, spawns the daemon)

`scripts/smoke.ps1` boots `omni daemon` in the background with mock
providers, waits for `/health`, and hits every public REST endpoint and
the JSON-RPC dispatcher. It exits non-zero on any failure.

```powershell
cd omni-assistant
powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1
# expect: "ALL CHECKS PASSED"
```

Override host/port with `OMNI_SMOKE_HOST` / `OMNI_SMOKE_PORT`. Set
`OMNI_SMOKE_NO_CLEANUP=1` to leave the daemon running for manual
inspection after the script exits.

---

## 11. Where to go next

- **`MASTER_TEST_PLAN.md`** — every feature, every acceptance criterion, the architecture map.
- **`docs/RESEARCH_ANALYSIS.md`** — which research source informed which subsystem.
- **`docs/ROADMAP.md`** — what's planned for Week 2 / Month 1 / Month 2+.
- **`docs/ETHICS.md`** — what's in-scope (defensive) and out-of-scope (offensive) for the crypto + robotics tools.
- **`docs/REVENUE_NOTES.md`** — what's planned for monetization (Phases 1–3) and what's deliberately not coded (data-licensing + trade-fee paths require legal review).
- **`docs/OPENCLAW_INTEGRATION.md`** — the MCP server surface in detail.
- **`NO_MOCKS_IMPLEMENTATION_PLAN.md`** — the gap-by-gap plan the Sprint 1 changes (test suite, deterministic endpoints, real `message_id`) are closing. The 12 phases in §1 are now done; the rest of the document is the roadmap for Sprint 2+.
- **`TESTING_GUIDE.md`** — the runnable checklist (Tiers 1–8) for user-as-tester verification.

---

## 12. Troubleshooting cheatsheet

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: omni` | Run from the `omni-assistant/` root; ensure `pip install -e .` ran. |
| `ModuleNotFoundError: psutil` | `pip install psutil` (only needed for `omni profile`). |
| `pip install -e ".[…ros]"` fails on Windows with `No matching distribution for rclpy>=3.0` | `rclpy` has no PyPI wheel on Windows. Drop `[ros]` (you only need it on Linux + a real ROS2 install). |
| `omni chat "…"` raises `ProviderError: nvidia_nim: 404 …` even though I never set `OMNI_LIVE=1` | An older build of OMNI picked a configured live provider even in mock mode. Pull the latest; mock mode now strictly honors `OMNI_LIVE=0` and never calls the network. |
| `omni profile` says `GPU available = False` but I have an NVIDIA / AMD GPU | The profiler tries (a) torch CUDA, (b) `nvidia-smi` on PATH, (c) Windows PowerShell CIM `Win32_VideoController`. Update OMNI; if it still says False, open `powershell.exe` and run `Get-CimInstance Win32_VideoController` — if that returns nothing, your GPU driver isn't exposing itself (a clean reinstall of the GPU driver fixes it). |
| `omni profile` says `Network (Mbps) = 0.0` but my internet works | The probe downloads only 1 KiB from `https://www.google.com/generate_204`; a sub-100 ms round-trip computes to ~0 Mbps. OMNI now clamps any positive value to a 10 Mbps floor so you get a non-zero number whenever you have working internet. If you actually see 0.0, the probe is failing — check `python -c "import urllib.request; urllib.request.urlopen('https://www.google.com/generate_204', timeout=3)"`. |
| `omni daemon` says "Address already in use" | Run `python -m omni daemon status` — it will print the offending PID. Then `python -m omni daemon stop` to terminate it (refuses to kill non-OMNI processes unless you pass `--force`). Or run `python -m omni daemon --port 8765` to bind a different port. |
| `omni daemon` says "Address in use" | Change `OMNI_PORT` in `.env` (or pass `--port`), or kill the other process. |
| `omni robot ros-check` says rclpy missing | ROS2 not installed; either install it or stay in sim mode. |
| `omni robot rdt-check` says no CUDA | You don't have an NVIDIA GPU; stay in classical-IK mode (default). |
| `omni worker` exits immediately | Redis not running: `docker run -d -p 6379:6379 redis:7`. |
| Frontend shows "Network Error" | Daemon not running. Start it: `python -m omni daemon`. |
| Electron window opens but no UI | `npm run build` in `frontend/` first, or run `npm run dev` on :5173. |
| 👍/👎 click does nothing visible in the Chat panel | The `message_id` was empty (e.g. an error path). Check the Network tab — `/feedback` should return `{"status":"learned"}`. If it returns `not_found`, restart the daemon so it picks up the new memory-write code path. |
| `omni scan` reports risk=68 on `Vulnerable.sol` | You're on an old build. Pull and re-install — the regex upgrade lifts this to 88. |
| Pytest can't import `omni.*` | Make sure you ran `pip install -e ".[memory]"` from `omni-assistant/`. The tests add `src/` to `sys.path` as a fallback, but a proper install is the recommended path. |

Enjoy! 🎉
