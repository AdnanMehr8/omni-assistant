# TESTING GUIDE — OMNI-ASSISTANT v0.1

> A **runnable** test checklist. Every row is a single command you can paste
> and verify. As you work through it, tick the boxes. When all are ticked,
> you've verified the v0.1 surface end-to-end.
>
> This is the **user-as-tester** version. For the engineering acceptance
> criteria, see `MASTER_TEST_PLAN.md` §4 + §7.

---

## 0. Pre-flight

```bash
cd omni-assistant
pip install -e .
python -m omni --version
# expect: OMNI-ASSISTANT v0.1 ...
```

```bash
python -c "import omni; print('imports ok')"
# expect: imports ok
```

If you want to test the Celery/Redis path:

```bash
docker run -d --rm -p 6379:6379 --name omni-redis redis:7
```

---

## TIER 1 — Mock mode (zero keys, zero network, must work everywhere)

### 1.1 CLI help + config

- [ ] `python -m omni --help` → lists 14 subcommands.
- [ ] `python -m omni --config` → prints resolved Settings table.
- [ ] `python -m omni status` → status rows use ASCII `[OK]` / `[--]` markers (no Unicode glyphs that crash on Windows console cp1252).

### 1.2 Chat (mock provider)

- [ ] `python -m omni chat "explain reentrancy"`
  → expect panel with reentrancy explanation + `tokens: in=N out=M latency=0ms`.
- [ ] `python -m omni chat "what is a flashloan"`
  → expect flash-loan answer.
- [ ] `python -m omni chat "compute IL for ratio 0.3"`
  → expect IL answer.
- [ ] `python -m omni chat "go to the kitchen"`
  → expect the heuristic answer ("Got it: kitchen is a known location…").
- [ ] `python -m omni chat "hi"`
  → expect the friendly "I'm running on the MockProvider" answer.

### 1.3 Status + profile

- [ ] `python -m omni status`
  → expect a 10-row table (9 providers + Mock) with rate/avail/health/breaker.
- [ ] `python -m omni profile`
  → expect a CPU/RAM/GPU/Net table + a deployment mode (cloud_only / hybrid / local_first / fully_local).

### 1.4 Memory

- [ ] `python -m omni memory stats`
  → after running a few `chat` commands, expect total ≥ 1.
- [ ] Re-run `omni chat "naming for javascript"` → expect response that mentions camelCase (the first run seeded a positive memory about camelCase).

### 1.5 Crypto tools

- [ ] `python -m omni crypto exploits --root-cause reentrancy`
  → expect 5 rows: The DAO, Siren, Rari, HopeLend, Solidly.
- [ ] `python -m omni crypto exploits --protocol curve`
  → expect ≥ 1 row mentioning Curve.
- [ ] `python -m omni crypto exploits --chain arbitrum`
  → expect ≥ 1 row mentioning arbitrum.
- [ ] `python -m omni crypto primitives --recommend "password storage"`
  → expect PBKDF2 / scrypt / Argon2.
- [ ] `python -m omni crypto primitives --recommend "post-quantum"`
  → expect ML-KEM / ML-DSA / SLH-DSA.
- [ ] `python -m omni crypto primitives --list hash`
  → expect SHA-256 / SHA-3 / BLAKE2 / SM3.
- [ ] `python -m omni defi iloss 0.3`
  → expect `IL(ratio=0.3) = 15.73%`.
- [ ] `python -m omni defi iloss 0.5 --numerical`
  → expect `0.05719095841793653`.
- [ ] `python -m omni defi tvl aave`
  → expect TVL bucket table (tvl/staking/pool2/borrowed/ownTokens).
- [ ] `python -m omni scan --sol data/examples/Vulnerable.sol`
  → expect 5 findings (reentrancy + 3× missing_access_control + tx_origin_auth) + risk **88**/100 (was 68 before the `.call{value:..}("")` regex landed).
- [ ] `python -m omni crypto token-safety data/examples/risky_mint.json`
  → expect band=`risky`, score=25, 3 checks failing.
- [ ] `python -m omni crypto token-safety So11111111111111111111111111111111`
  → expect band=`safe`, score=100 (bare address → synthetic best-case).

### 1.6 Robotics (simulator)

- [ ] `python -m omni robot parse "go to the kitchen and find the red cup"`
  → expect 2 subtasks: NavigateTo(kitchen) + Manipulate(red cup, find).
- [ ] `python -m omni robot parse "pick up the red cup in the kitchen"`
  → expect 2 subtasks (same).
- [ ] `python -m omni robot parse "hello"`
  → expect needs_clarification: "no recognized verb…".
- [ ] `python -m omni robot run "go to the kitchen" --sim`
  → expect plan + "arrived at 'kitchen'" + final state `arrived`. The mission starts in a guaranteed-free cell (1, 1) and fails with `state=failed` if no path is found (rather than silently emitting zero steps).
- [ ] `python -m omni robot fk --arm two_link --joints 0.0,0.0`
  → expect a 4×4 SE(3) matrix with the end-effector at (1.5, 0, 0) (L1+L2 on the X axis).
- [ ] `python -m omni robot ik --arm two_link --target 1.0,0.5,0`
  → expect `IK success=…: [j1, j2]`.
- [ ] `python -m omni robot plan --from 1,1 --to 1,2 --algo astar`
  → expect 2 steps (cells), starting at (1, 1) and ending at (1, 2). Coordinates are auto-detected as **cells** (small ints) vs **meters** (non-integer).
- [ ] `python -m omni robot plan --from 0.0,0.0 --to 1.0,1.0 --algo astar`
  → expect the meters-mode path: 0.0/0.5 m = cell 0, 1.0/0.5 m = cell 2; at minimum the (0, 0) → (1, 1) cell path is returned.
- [ ] `python -m omni robot ros-check`
  → expect `ROS: disabled (set OMNI_ROS=1 to enable)`.
- [ ] `python -m omni robot rdt-check`
  → expect `RDT: disabled (set OMNI_RDT=1 to enable)`.

### 1.7 Continuous work (no Redis)

- [ ] `python -m omni jobs create --name test --task omni.work.tasks.debug_task --interval 10`
  → expect `Created job id=… name=test status=pending`.
- [ ] `python -m omni jobs list`
  → expect 1 row.
- [ ] `python -m omni jobs cancel <id>`
  → expect `OK` (or "not found" if you re-ran without a real id).

### 1.8 MCP server

- [ ] `python -m omni mcp --help` → expect `serve` subcommand listed.
- [ ] (Test with a tiny Python client — see below.)
  ```bash
  python -c "
  import asyncio
  from mcp import ClientSession, StdioServerParameters
  async def main():
      p = StdioServerParameters(command='python', args=['-m','omni','mcp','serve'])
      s = ClientSession(p)
      await s.initialize()
      tools = await s.list_tools()
      print('tools:', [t.name for t in tools])
      r = await s.call_tool('omni_crypto_primitives_recommend', {'task':'password storage'})
      print('r:', r)
  asyncio.run(main())
  "
  ```
  → expect ≥ 15 tools listed + a recommendation including Argon2.

### 1.9 OpenClaw descriptor export

- [ ] `python -m omni openclaw export --out dist/openclaw-plugin`
  → expect two "wrote …" lines.
- [ ] `cat dist/openclaw-plugin/provider.json` → expect a JSON with the 9 provider keys.
- [ ] `cat dist/openclaw-plugin/memory.json` → expect a memory descriptor with `dreaming.enabled: true`.

---

## TIER 2 — Unified daemon (HTTP + WS + JSON-RPC)

### 2.1 Start the daemon

- [ ] `python -m omni daemon &`
- [ ] Wait 3 seconds, then `curl -s http://127.0.0.1:8000/health | python -m json.tool` → expect `service: "omni-assistant"`, `version: "0.1.0"`, and 10 providers.
- [ ] (Host/port override) `python -m omni daemon --host 0.0.0.0 --port 8765` and re-hit `/health` on the new port. Use this when :8000 is busy or when running the Electron shell against a custom dev port.

### 2.2 REST

- [ ] `curl -s -X POST http://127.0.0.1:8000/v1/chat -H "Content-Type: application/json" -d '{"messages":[{"role":"user","content":"hello"}]}' | python -m json.tool`
  → expect `text`, `provider: "mock"`, `routing_decision` dict, and a non-empty `message_id` (a 16-char content hash, **not** a UUID).
- [ ] `curl -s -X POST http://127.0.0.1:8000/feedback -H "Content-Type: application/json" -d '{"message_id":"<from above>","positive":true}' | python -m json.tool`
  → expect `status: "learned"`. The feedback round-trip now finds the row (it was previously returning `not_found` because the WS path generated a fresh UUID on every `done` event).
- [ ] `curl -s -X POST http://127.0.0.1:8000/v1/chat -H "Content-Type: application/json" -d '{"messages":[{"role":"user","content":"q1"},{"role":"assistant","content":"a1"},{"role":"user","content":"q2"}]}' | python -m json.tool`
  → expect the assistant to see **all three** messages. Previously the server collapsed the list down to a single augmented user message, which destroyed the multi-turn context.
- [ ] `curl -s -X POST http://127.0.0.1:8000/robot/fk -H "Content-Type: application/json" -d '{"arm":"two_link","joints":[0,0]}' | python -m json.tool`
  → expect a 4×4 `T` matrix (16 numbers) with the end-effector at (1.5, 0, 0).
- [ ] `curl -s -X POST http://127.0.0.1:8000/robot/ik -H "Content-Type: application/json" -d '{"arm":"two_link","target":[1.0,0.5,0]}' | python -m json.tool`
  → expect a 2-element `joints` array + a `success` boolean.
- [ ] `curl -s -X POST http://127.0.0.1:8000/robot/plan -H "Content-Type: application/json" -d '{"from":[1,1],"to":[1,2],"algo":"astar"}' | python -m json.tool`
  → expect `steps >= 1` and the path list starts with `[1,1]`.
- [ ] `curl -s 'http://127.0.0.1:8000/crypto/defi/iloss?ratio=0.5' | python -m json.tool`
  → expect `il_pct` ≈ 5.719 (no LLM round-trip — pure constant-product math).
- [ ] `curl -s 'http://127.0.0.1:8000/crypto/defi/tvl?protocol=aave' | python -m json.tool`
  → expect a 5-bucket decomposition object.
- [ ] `curl -s -X POST http://127.0.0.1:8000/crypto/token-safety -H "Content-Type: application/json" -d '{"mint_info":{"mint_authority":null,"freeze_authority":null,"lp_burned":true,"supply_locked":true}}' | python -m json.tool`
  → expect `band: "safe"`, `score: 100`, all 4 checks `passed: true`.
- [ ] `curl -s 'http://127.0.0.1:8000/crypto/primitives?task=password%20storage' | python -m json.tool`
  → expect a `recommendations` array including Argon2 (or scrypt/PBKDF2).

### 2.3 JSON-RPC

- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | python -m json.tool`
  → expect `protocolVersion: "0.1.0"` and a `capabilities` map.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":2,"method":"rpc.discover","params":{}}' | python -m json.tool`
  → expect a list of **20+** method names (initial 11 + the Sprint 1.7 robotics set + the Sprint 1.8 crypto-math set + the Sprint 1.10 `conversation/start` update).
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":3,"method":"crypto/exploits_search","params":{"root_cause":"reentrancy"}}' | python -m json.tool`
  → expect `result.items` with 5 incidents.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":4,"method":"robot/parse","params":{"text":"go to the kitchen and find the red cup"}}' | python -m json.tool`
  → expect 2 subtasks.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":5,"method":"crypto/contract_analyze","params":{"source":"pragma solidity ^0.7.6; contract V { mapping(address => uint) public bal; function withdraw() public { uint amt = bal[msg.sender]; (bool ok,) = msg.sender.call{value: amt}(\"\"); bal[msg.sender] = 0; } }"}}' | python -m json.tool`
  → expect ≥ 1 finding + a `risk_score` ≥ 20.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":6,"method":"robot/fk","params":{"arm":"two_link","joints":[0,0]}}' | python -m json.tool`
  → expect `result.T` (16 numbers) and `result.joints` = `[0, 0]`.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":7,"method":"crypto/defi_iloss","params":{"ratio":0.5}}' | python -m json.tool`
  → expect `result.il_pct` ≈ 5.719.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":8,"method":"crypto/token_safety","params":{"mint_info":{"mint_authority":null,"freeze_authority":null,"lp_burned":true,"supply_locked":true}}}' | python -m json.tool`
  → expect `result.band` = `"safe"`.
- [ ] `curl -s -X POST http://127.0.0.1:8000/rpc -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":9,"method":"conversation/start","params":{"messages":[{"role":"user","content":"hi"},{"role":"assistant","content":"hello"},{"role":"user","content":"explain reentrancy"}]}}' | python -m json.tool`
  → expect `result.conversation_id` (a 16-char content hash) and `result.text` that reflects the multi-turn context (not just a stripped user message).

### 2.4 Stop the daemon

- [ ] `fg` then `Ctrl-C` (or `kill %1`).

---

## TIER 3 — Web frontend (React/Vite)

### 3.1 Install + run

- [ ] `cd frontend && npm install`
- [ ] `npm run dev` → expect "Local: http://localhost:5173/".
- [ ] Open `http://localhost:5173` in a browser.

### 3.2 Chat pane

- [ ] Type "explain reentrancy" → response streams in.
- [ ] Click 👍 on the response → POST /feedback fires (check Network tab). Response body is `{"status":"learned"}` (was `{"status":"not_found"}` before Sprint 1.9).
- [ ] Inspect the assistant bubble in DevTools: `id` is a 16-character hex string (the persisted memory row's content_hash), not a UUID.
- [ ] Status bar shows `daemon:8000` and updates as you interact.

### 3.3 Design pane

- [ ] Click T (text) / ▭ (rect) / ⊙ (circle) to add shapes.
- [ ] Click "Suggest palette" → LLM call returns colors, swatches appear.
- [ ] Click "Export PNG" → file downloads.

### 3.4 Code pane

- [ ] Pick a template (vanilla/React/Vue).
- [ ] Edit HTML/CSS/JS → iframe preview updates in 300ms.
- [ ] Click "AI fix" → LLM returns a corrected version, applied.
- [ ] Click "Download .zip" → archive downloads.

### 3.5 Jobs pane

- [ ] Create a job with `*/1 * * * *` (every minute).
- [ ] Watch the status column flip as the next minute rolls.
- [ ] Cancel a job → status → `canceled`.
- [ ] The interval column reads the value correctly even if the backend returns `interval_sec` (current) or `interval_s` (legacy schema).

### 3.6 Robotics pane

- [ ] Click "Parse" on the kitchen mission → 2 subtasks appear.
- [ ] Click "Run (sim)" → log lines appear in the right panel.
- [ ] In the FK section, type `joints = [0, 0]`, click "FK" → a 4×4 SE(3) matrix is rendered (call goes to `/robot/fk` — no LLM involved).
- [ ] In the Plan section, fill `from = (1, 1)`, `to = (1, 2)`, click "Plan" → steps ≥ 1 returned.

### 3.7 Crypto pane

- [ ] **Exploits** tab: choose "reentrancy", click Search → 5 rows.
- [ ] **Defi** tab: move the slider, click Compute → IL updates with the slider's ratio. The displayed value comes from `/crypto/defi/iloss` (no LLM round-trip).
- [ ] **Audit** tab: click Analyze on the default code → **5** findings, risk **88**/100.
- [ ] **Token** tab: click Score → band=risky, score=25 (the default JSON has an active mint authority).
- [ ] **Token** tab: replace the JSON with `{"mint_authority":null,"freeze_authority":null,"lp_burned":true,"supply_locked":true}` → click Score → band=safe, score=100.
- [ ] **Primitives** tab: type "password storage", click Ask → Argon2 / scrypt / PBKDF2 appear in the table (no LLM round-trip — pulled from the 30-entry catalog).

### 3.8 Settings pane

- [ ] Live provider status table auto-refreshes every 5 seconds.
- [ ] OMNI_LIVE / OMNI_ROS / OMNI_RDT flags displayed.

---

## TIER 4 — Live LLM mode (real API keys)

### 4.1 Configure

- [ ] Get a free key from https://console.groq.com.
- [ ] Create `.env` with:
  ```
  OMNI_LIVE=1
  GROQ_API_KEY=gsk_...
  ```
- [ ] `python -m omni chat "write a haiku about distributed systems"`
  → expect real Groq response (not the Mock canned one), tokens > 0.

### 4.2 Multi-provider

- [ ] Add a second key (e.g. `TOGETHER_API_KEY`).
- [ ] `python -m omni status` → both Groq + Together show "live".
- [ ] `python -m omni chat "complex reasoning task"` → router picks the
  higher-priority provider; verify via `routing_decision` in the response.

---

## TIER 5 — Continuous work with Redis

### 5.1 Start Redis

- [ ] `docker run -d --rm -p 6379:6379 --name omni-redis redis:7`
- [ ] `docker ps` → see omni-redis running.

### 5.2 Start worker + beat

- [ ] `python -m omni worker &` → expect "Celery worker".
- [ ] `python -m omni beat &` → expect "Celery beat".

### 5.3 Create a long-running job

- [ ] `python -m omni jobs create --name hourly-scan --task omni.work.tasks.crypto_scan_task --cron "0 * * * *" --params '{"contract_path": "data/examples/Vulnerable.sol"}'`
- [ ] `python -m omni jobs list` → expect the new job.
- [ ] Within 1 minute, the worker should run it; `last_result` should populate.

### 5.4 Multi-day task (resumability check)

- [ ] Create a 1-hour debug task: `python -m omni jobs create --name long --task omni.work.tasks.debug_task --interval 1`
  (yes, this is wrong interval, but for testing)
- [ ] Kill the worker (`kill %2`), wait 30s, restart it (`python -m omni worker &`).
- [ ] Confirm the job resumes.

---

## TIER 6 — Electron desktop app

### 6.1 Install + dev

- [ ] `cd electron && npm install`
- [ ] `npm run dev`
  → expect an Electron window titled "OMNI-ASSISTANT" to open.
  → expect the daemon child process to be spawned automatically.
  → expect the same React UI as the web version, in a native window.

### 6.2 Native features

- [ ] Tray icon: (only if you have `electron/assets/tray.png`) right-click → "Show window" / "Quick chat" / "Quit".
- [ ] Menu: File → Quit.
- [ ] Notifications: trigger a job completion → OS notification appears.
- [ ] Single-instance: launch a second `npm run dev` → second instance focuses the existing window.

### 6.3 Build (optional, needs real icon assets)

- [ ] Place `icon.ico` (Win) / `icon.icns` (Mac) / `icon.png` (Linux) in `electron/assets/`.
- [ ] `npm run build` → expect an installer in `electron/dist-electron/`.

---

## TIER 7 — OpenClaw peer runtime

### 7.1 Standalone stdio test

- [ ] `python -m omni mcp serve &`
- [ ] In a separate terminal, run the Python MCP client from §1.8 above.
- [ ] Confirm 15+ tools are listed and `omni_crypto_primitives_recommend` works.

### 7.2 OpenClaw integration

- [ ] Install OpenClaw (per its README).
- [ ] Add to OpenClaw's config:
  ```yaml
  mcp_servers:
    omni:
      command: python
      args: ["-m", "omni", "mcp", "serve"]
  ```
- [ ] In OpenClaw's chat: ask "find reentrancy exploits" → expect OMNI results to come back.
- [ ] In OpenClaw's chat: ask "go to the kitchen" → expect robot mission parsed.

### 7.3 OpenClaw plugin descriptor format

- [ ] `python -m omni openclaw export --out dist/openclaw-plugin`
- [ ] Validate: `python -c "import json; print(json.load(open('dist/openclaw-plugin/provider.json'))['providers'])"` → expect list of 9.

---

## TIER 8 — Hardware robotics (optional, requires ROS2 + optionally a GPU)

### 8.1 ROS2 bridge

- [ ] Install ROS2 (Humble or Iron).
- [ ] `source /opt/ros/humble/setup.bash`
- [ ] `OMNI_ROS=1 python -m omni robot ros-check`
  → expect "ROS: enabled, rclpy available".
- [ ] `OMNI_ROS=1 python -m omni robot run "go to the kitchen"`
  → expect the executor to publish `/cmd_vel` messages.

### 8.2 RDT-1B manipulation

- [ ] Download RDT-1B checkpoint (~2 GB) from the official source.
- [ ] `set OMNI_RDT=1`
- [ ] `set RDT_CHECKPOINT_PATH=/path/to/rdt-1b.pt`
- [ ] `python -m omni robot rdt-check`
  → expect "RDT: enabled, GPU present, checkpoint OK".
- [ ] `python -m omni robot run "pick up the red cup" --rdt`
  → expect the executor to encode the instruction, step the policy, and publish action chunks.

---

## TIER 9 — Test suite + smoke (Sprint 1.11 / 1.12)

### 9.1 Pytest (offline, no daemon)

- [ ] `cd omni-assistant`
- [ ] `pip install -e ".[memory]"`
- [ ] `python -m pytest tests/ -v`
  → expect **16 passed** across 5 test files:
  - `test_crypto_defi_alias.py` (2 tests) — Sprint 1.2: `get_protocol()` snake_case alias
  - `test_crypto_reentrancy.py` (3 tests) — Sprint 1.6: regex variants and `analyze_contract` risk ≥ 80
  - `test_robotics_kinematics.py` (5 tests) — Sprint 1.7: FK shape, IK API, A* cells/meters
  - `test_crypto_math.py` (4 tests) — Sprint 1.8: token-safety bands, primitive recommender
  - `test_memory_round_trip.py` (2 tests) — Sprint 1.9/1.10: feedback round-trip + negative-feedback exclusion from `<memory>` block
- [ ] Confirm no test pollutes the real `data/omni.db` — the tests redirect `OMNI_HOME` to a per-test tmp dir.

### 9.2 Smoke (Windows PowerShell)

- [ ] `cd omni-assistant`
- [ ] `powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1`
  → expect `[smoke] ALL CHECKS PASSED` after ~5 s. The script:
  1. Starts the daemon in the background on `127.0.0.1:8765` (override with `OMNI_SMOKE_PORT`).
  2. Polls `/health` until 200.
  3. Hits `/crypto/{exploits,scan,defi/iloss,token-safety,primitives}`, `/robot/{fk,plan}`, and `/rpc` (rpc.discover).
  4. Kills the daemon unless `OMNI_SMOKE_NO_CLEANUP=1` is set.
- [ ] If any check fails, look at `data/smoke.daemon.err.log`.

### 9.3 CI

- [ ] Push to a branch → `.github/workflows/ci.yml` runs pytest on `ubuntu-latest` and `windows-latest`, Python 3.11 and 3.12.
- [ ] All four matrix cells must be green before merge.

---

## Sign-off checklist

When every box above is ticked:

- [ ] All TIER 1–3 boxes (mock mode, daemon, web UI) green.
- [ ] At least TIER 4 (live mode with one key).
- [ ] Optional: TIER 5 (Redis), TIER 6 (Electron), TIER 7 (OpenClaw), TIER 8 (ROS2 / RDT).
- [ ] Required: TIER 9 (pytest + smoke.ps1 + CI) — Sprint 1's "no mocks" deliverable.

You have verified the v0.1 surface of OMNI-ASSISTANT. 🎉

---

## Common failure modes

| Symptom | Likely cause | Fix |
|---|---|---|
| `omni chat` says "all unconfigured" | `OMNI_LIVE=0` and Mock was somehow excluded | Re-check `config/providers.yaml` for the `mock:` block. |
| Frontend shows "Network Error" | Daemon not running | Start it: `python -m omni daemon`. |
| `omni worker` exits immediately | Redis not running | `docker run -d -p 6379:6379 redis:7`. |
| `omni robot ros-check` says rclpy missing | ROS2 not installed or not sourced | Install ROS2 + `source /opt/ros/<distro>/setup.bash`. |
| `omni robot rdt-check` says no CUDA | No NVIDIA GPU | Stay in classical-IK mode (default). |
| `Electron` window opens but no UI | `frontend/dist` not built | Run `npm run dev` in `frontend/` first, or `npm run build` to produce `dist/`. |
| `omni mcp serve` exits immediately | mcp SDK not installed | `pip install -e .` (it's in `pyproject.toml` `dependencies`). |
| `chat` always says "Hi! I'm running on the MockProvider" | `OMNI_LIVE=0` (intentional) | To use real providers: set `OMNI_LIVE=1` + add API keys to `.env`. |
| `omni chat "go to the kitchen"` doesn't mention kitchen | The mock's regex caught it differently | Inspect `src/omni/providers/mock.py` `_CANNED` table. |
| `omni openclaw export` writes 0 files | `config/providers.yaml` is empty | Verify the file was written and has the `providers:` list. |
| `omni scan` on `Vulnerable.sol` reports risk 68 | Outdated build (pre-Sprint 1.6) | Pull & reinstall — the new regex lifts the score to 88. |
| `/feedback` returns `{"status":"not_found"}` | Daemon is on the pre-Sprint 1.9 build that generated a random UUID on `done` | Restart the daemon so it picks up the `learn_from_interaction` write-before-acknowledge code path. |
| `/robot/plan` returns 0 steps for `(1,1) → (1,2)` | Pre-Sprint 1.7 build that always treated coordinates as meters | Pull & reinstall — the `_looks_meters` heuristic now distinguishes cell (small int) from meter (non-integer) coordinates. |
| Pytest collects 0 tests | Test discovery path is wrong | Run from `omni-assistant/` (where `pyproject.toml` is), with `pip install -e .` already done. |
| `smoke.ps1` says `/health` never returned 200 | Another daemon is already on the port | `OMNI_SMOKE_PORT=8800 powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1`. |
