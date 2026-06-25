# NO-MOCKS IMPLEMENTATION PLAN

Date: 2026-06-21

Goal: turn OMNI-ASSISTANT from a documented v0.1 demo with intentional stand-ins into a production-credible app where user-visible features either call real systems or clearly require explicit setup.

This plan is based on `MOCKS_AND_GAPS.md`, source inspection, smoke commands, `docs/RESEARCH_ANALYSIS.md`, and the local sibling research repos under `C:\Users\herry\OneDrive\Desktop\projectsd\New folder`.

## Definition of Done

No feature should silently pretend. Each surface must be one of:

1. Real and verified end-to-end.
2. Disabled behind a visible setup gate with exact missing requirements.
3. Removed from the UI/CLI until a real backend exists.

The app is "no mocks" only when `MockProvider`, deterministic pseudo-embeddings, canned crypto data, synthetic token safety, simulator-only robotics, and placeholder voice/video/vision are not used in normal real-mode flows.

## Phase 0 - Fix Broken Contracts First

These are not mock removals; they are correctness gates found during smoke testing.

1. Fix Windows CLI Unicode crashes.
   - Files: `src/omni/commands/chat.py`, `src/omni/commands/status.py`, `src/omni/commands/robot.py`, frontend text where needed.
   - Replace emoji / Greek / symbols in CLI output with ASCII, or force UTF-8-safe console handling globally.
   - Current failures:
     - `python -m omni chat "hello"` crashes on robot emoji.
     - `python -m omni status` crashes on circle glyphs.
     - `python -m omni robot fk --arm two_link --joints 0.1,0.2` crashes on theta glyph.

2. Fix DeFi function naming mismatch.
   - Files: `src/omni/commands/defi.py`, `src/omni/mcp/tools.py`, `docs/OPENCLAW_INTEGRATION.md`.
   - Current code imports `get_protocol`; implementation is `getProtocol`.
   - Prefer adding a canonical `get_protocol()` wrapper and migrating callers to snake_case.
   - Current failure: `python -m omni defi tvl aave`.

3. Fix frontend API typo.
   - File: `frontend/src/crypto/CryptoPanel.tsx`.
   - Change `api.exploots(...)` to `api.exploits(...)`.

4. Fix Electron daemon launch contract.
   - Files: `electron/main.ts`, `src/omni/commands/daemon.py`.
   - Electron calls `python -m omni daemon --host --port`; CLI only supports `--with-scheduler`.
   - Either add `--host` and `--port` to the daemon command or pass `OMNI_HOST` / `OMNI_PORT` env vars from Electron.

5. Fix job field mismatch in frontend.
   - Files: `frontend/src/types.ts`, `frontend/src/jobs/JobsPanel.tsx`, `src/omni/work/jobs.py`.
   - Backend returns `interval_sec`; UI reads `interval_s`.
   - Normalize API response shape or update frontend types and render code.

6. Fix robotics mission executor correctness.
   - Files: `src/omni/robotics/executor.py`, `src/omni/robotics/world.py`, `src/omni/robotics/mission.py`.
   - Current smoke result for `go to the kitchen and find the red cup` reports `0 cells`, still "arrived", and final state `manipulating`.
   - Start pose must be inside free space, no-path must fail, and mission state transitions must advance correctly.

7. Fix Solidity reentrancy detection.
   - File: `src/omni/tools/crypto/contract_analyzer.py`.
   - `data/examples/Vulnerable.sol` uses `msg.sender.call{value: amt}("")`; analyzer misses it because the regex expects `.call(`.
   - Add tests for `.call{value: ...}("")`, `.call("")`, `.send`, `.transfer`, and state update ordering.

## Phase 1 - Remove Fake UI Paths

These are the easiest "no mocks" wins because real backend functions already exist.

1. Robotics FK must not use the LLM.
   - File: `frontend/src/robotics/RoboticsPanel.tsx`.
   - Add REST endpoints `POST /robot/fk`, `POST /robot/ik`, `POST /robot/plan`.
   - Wire FK button to `MathLib.fk`, not to `api.chat(... "pretend")`.

2. Crypto UI must use deterministic crypto functions.
   - Files: `frontend/src/crypto/CryptoPanel.tsx`, `frontend/src/api.ts`, `src/omni/daemon/rest.py`.
   - Add endpoints:
     - `GET /crypto/defi/iloss?ratio=...`
     - `GET /crypto/defi/tvl?protocol=...`
     - `POST /crypto/token-safety`
     - `GET /crypto/primitives?task=...`
   - Replace LLM calls for IL, token safety, and primitives.

3. Chat streaming must persist memory and return the real observation id.
   - Files: `src/omni/daemon/ws_handler.py`, `frontend/src/chat/ChatPanel.tsx`.
   - WS currently streams but does not save the final assistant response; UI gives assistant messages random ids, so feedback cannot update memory.
   - Accumulate streamed chunks, save to memory, send `message_id` / `observation_id` in final `done` event.

4. REST chat memory should preserve message history.
   - File: `src/omni/daemon/rest.py`.
   - Current memory enhancement replaces the entire message list with one user message.
   - Keep system/history messages and only enhance the last user turn.

## Phase 2 - Real Voice, Vision, Video

1. Implement real local STT first.
   - Files: `src/omni/modal/processors.py`, `src/omni/daemon/rest.py`, `src/omni/daemon/ws_handler.py`, `frontend/src/chat/ChatPanel.tsx`.
   - Add optional dependency group `voice`: `faster-whisper`, `soundfile` or `ffmpeg-python`.
   - Add endpoint `POST /v1/audio/transcribe`.
   - Frontend mic should record audio, POST it, then send transcribed text into chat.
   - If dependencies/model are missing, show a setup error; do not return "not implemented".

2. Add cloud STT as a configurable fallback.
   - Add provider abstraction for Deepgram / AssemblyAI / Google / OpenAI-compatible transcription.
   - Keep local Whisper as default for privacy.

3. Implement vision encoding or direct VLM routing.
   - Replace byte-length pseudo-embeddings in `VisionProcessor`.
   - Option A: CLIP/SigLIP local embedding.
   - Option B: route image bytes to Gemini / NVIDIA / OpenRouter VLM with real multipart content support.

4. Implement video understanding.
   - Minimal real path: sample frames with ffmpeg/OpenCV, run vision processor on frames, summarize.
   - Better path: route video to a provider that supports video input when configured.

## Phase 3 - Real Provider Layer

1. Remove mock from normal live mode.
   - Files: `src/omni/router/router.py`, `config/routing_matrix.yaml`.
   - In `OMNI_LIVE=1`, fallback to mock should be opt-in only, for dev/test.
   - If no provider succeeds in live mode, return a clear provider error instead of a canned answer.

2. Use `router.chat()` consistently.
   - Files: `src/omni/commands/chat.py`, `src/omni/daemon/ws_handler.py`, `src/omni/daemon/rest.py`.
   - CLI and WS currently use `route_request().complete/stream`, bypassing the full fallback chain.
   - Add a streaming fallback chain so WS can fail over too.

3. Add provider-specific request translators.
   - Files: `src/omni/router/translator.py`, all `src/omni/providers/*.py`.
   - Google: support `systemInstruction`, tool/function calling, JSON mode where supported, image/video parts.
   - NVIDIA/OpenRouter: support multimodal message content.
   - Hugging Face: model-specific URLs/tasks and chat template handling.
   - Replicate: create prediction, poll until succeeded/failed, return final output URL(s).
   - Cloudflare: model-routing, embeddings endpoint, streaming where available.

4. Add real provider health checks.
   - Files: `src/omni/ratelimit/health.py`, provider classes.
   - Each provider should expose a `health_check()` method.
   - Stop treating base URL 401/403 as fully healthy; distinguish reachable/auth-failed/model-ready.

5. Add real token accounting.
   - Files: `src/omni/providers/base.py`, `src/omni/memory/search.py`.
   - Add optional `tiktoken` or provider-specific token counters.
   - Prompt memory budget should use selected model context window, not fixed 500 tokens.

## Phase 4 - Real Memory / RAG

1. Make embedding backend explicit.
   - Files: `src/omni/memory/embeddings.py`, settings, health endpoint.
   - Return metadata: backend=`sentence-transformers` / `openai` / `mock`.
   - In no-mock mode, fail setup if only deterministic embeddings are available.

2. Enable real vector store path.
   - Files: `src/omni/memory/store.py`, `.env.example`, docs.
   - Honor `OMNI_CHROMA_PATH` by default in daemon/CLI, not `chroma_path=None`.
   - Add setup check for Chroma compatibility with the Python version.

3. Add dual-write reconciliation.
   - Files: `src/omni/memory/store.py`, `src/omni/memory/sqlite_store.py`, `src/omni/work/tasks.py`.
   - Add an outbox table for Chroma writes.
   - `reembed_task` should process missing/stale embeddings and pending vector upserts.

4. Enforce taxonomy and promotion.
   - Files: `src/omni/memory/taxonomy.py`, `sqlite_store.py`, `curator.py`.
   - Add columns for observation type/concept/access count/last_accessed.
   - Implement `should_promote`, dedupe near-duplicates, stale re-embedding, and memory show/search CLI.

## Phase 5 - Real Continuous Work

1. Make scheduled jobs actually execute and update state.
   - Files: `src/omni/work/tasks.py`, `src/omni/work/jobs.py`, `src/omni/work/scheduler.py`.
   - Wrap every task with JobStore status updates.
   - Save Celery task ids; job cancel should revoke running tasks when possible.

2. Resync dynamic jobs.
   - Current beat schedule only loads at startup.
   - Add watch/resync loop or replace Celery beat with an in-process scheduler reading JobStore.

3. Stream async job progress.
   - Files: `src/omni/daemon/ws_handler.py`, `src/omni/work/tasks.py`.
   - Broadcast job state/result over WS and MCP notifications.

4. Replace single-file crypto scan with directory/project scan.
   - File: `src/omni/work/tasks.py`.
   - Walk directories, dedupe by content hash, produce multi-file report.

## Phase 6 - Real Robotics

1. Add LLM structured parser only in live mode.
   - File: `src/omni/robotics/command_parser.py`.
   - Use router to emit validated `MissionPlan` JSON.
   - Keep regex parser as offline fallback, but clearly label it.

2. Replace demo world with real map adapters.
   - Files: `src/omni/robotics/world.py`, `ros_bridge.py`.
   - Add loaders for occupancy-grid YAML/PGM and ROS2 `nav_msgs/OccupancyGrid`.
   - Keep `kitchen_layout()` only for tests/demo.

3. Port real D* Lite and DWA from local PythonRobotics.
   - References:
     - `..\PythonRobotics-master\PythonRobotics-master\PathPlanning\DStarLite\d_star_lite.py`
     - PythonRobotics DWA implementation under `PathPlanning\DynamicWindowApproach`.
   - Replace A*-rerun `_dstar_lite`.
   - Replace P-controller `dwa_control` with dynamic-window sampling/scoring.

4. Use full ModernRobotics dynamics.
   - Reference: `..\ModernRobotics-master\ModernRobotics-master\packages\Python`.
   - Add optional dependency `modern_robotics`.
   - Delegate `forward_dynamics`, `computed_torque`, mass matrix, gravity, Coriolis to upstream APIs.

5. Make ROS2 backend a real node.
   - File: `src/omni/robotics/ros_bridge.py`.
   - Persistent node, reusable publishers/subscribers, `/cmd_vel`, `/odom`, `/map`, tf, emergency stop.
   - Executor should switch between sim and ROS cleanly.

6. Wire RDT only when real checkpoint is loaded.
   - File: `src/omni/robotics/rdt_policy.py`.
   - Reference: `..\RoboticsDiffusionTransformer-main\RoboticsDiffusionTransformer-main`.
   - Load policy, image encoders, text encoder, proprio inputs, action chunk output.
   - UI must show "requires GPU/checkpoint" until this passes.

## Phase 7 - Real Crypto / Security Data

1. Replace seeded exploit data with real imported dataset.
   - File: `src/omni/tools/crypto/exploit_db.py`.
   - Add import command for DeFiHackLabs incidents / local JSON.
   - Label seeded examples as sample data and exclude them in no-mock mode.

2. Replace cached price/TVL fallbacks in no-mock mode.
   - File: `src/omni/tools/crypto/defi_analytics.py`.
   - In real mode, network/API failure should be reported, not silently replaced with old values.

3. Fetch Solana mint info on-chain.
   - Files: `src/omni/tools/crypto/token_safety.py`, `src/omni/daemon/rest.py`.
   - Add Helius/Solana RPC or `solana-py` integration.
   - `token-safety <mint>` should fetch mint authority, freeze authority, LP burn, lock evidence.
   - Never treat a bare mint address as best-case synthetic in real mode.

4. Improve Solidity analysis.
   - Add Slither integration as optional/real scanner.
   - Keep regex analyzer only as fast fallback; show confidence.

## Phase 8 - Electron / Desktop Packaging

1. Add real icons.
   - Files: `electron/assets/icon.ico`, `icon.icns`, `icon.png`, `tray.png`.
   - `electron-builder.yml` currently points to missing files.

2. Compile Electron TypeScript before running/building.
   - Files: `electron/package.json`, `electron/tsconfig.json`.
   - `main` should point to compiled JS, not raw `main.ts`, unless runtime loader is configured.

3. Fix production renderer API base.
   - File: `frontend/src/api.ts`.
   - In packaged `file://` mode, relative fetches may not hit the daemon.
   - Use Electron preload bridge or configured daemon URL.

4. Add autostart.
   - Implement Windows Run key, macOS LaunchAgent, Linux `.desktop` autostart.
   - Honor `OMNI_AUTOSTART`.

5. Add supervised daemon lifecycle.
   - Restart crashed daemon with backoff.
   - Surface daemon logs and health in Settings.

## Phase 9 - Auth, Tenant Boundaries, Safety

1. Add local API token.
   - Files: `src/omni/daemon/rest.py`, `ws_handler.py`, `jsonrpc.py`, frontend/electron clients.
   - Local-only app can use generated bearer token stored in user config.
   - Reject unauthenticated REST/WS/RPC by default.

2. Add CORS hardening.
   - File: `src/omni/daemon/server.py`.
   - Remove wildcard CORS in production.

3. Add tenant/user scoping before remote use.
   - Memory, jobs, files, provider keys must be scoped.
   - Use Postgres + pgvector for multi-user; SQLite is okay only for local single-user.

4. Add safe code execution sandbox before webdev/data-ML tools become real.
   - Reference: Daytona research, RAGFlow sandbox notes, OpenClaw sandbox defaults.
   - Do not run arbitrary user/LLM code on the host.

## Phase 10 - MCP / OpenClaw Real Integration

1. Fix existing MCP tool failures.
   - `omni_crypto_defi_tvl` currently imports the wrong function name.

2. Add memory tools.
   - `omni_memory_search`, `omni_memory_add`, `omni_memory_record_decision`, `omni_memory_get`, `omni_memory_forget`.

3. Add MCP notifications for long-running work.
   - Robot mission state, job progress, chat streaming.

4. Move stdio transport to official SDK when practical.
   - Current stdio loop is minimal; HTTP path already uses SDK.

5. Validate with OpenClaw.
   - Reference: `..\openclaw-main\openclaw-main`.
   - Test tool listing, tool calls, error envelopes, and cancellation behavior.

## Phase 11 - Verification Spine

1. Add tests directory.
   - Unit tests for providers, router fallback, memory, crypto rules, robotics planner/state machine, jobs, daemon endpoints, MCP tools.

2. Add frontend tests/build.
   - `npm install`, `npm run build`, TypeScript check.
   - Catch errors like `api.exploots` and `interval_s`.

3. Add CI.
   - `.github/workflows/ci.yml`:
     - Python 3.11/3.12/3.13 on Windows/Linux.
     - `ruff check`.
     - `pytest`.
     - frontend build.
     - electron TypeScript build.

4. Add smoke scripts.
   - `scripts/smoke.ps1` for Windows:
     - `python -m omni --help`
     - `python -m omni status`
     - `python -m omni chat "hello"`
     - `python -m omni scan --sol data/examples/Vulnerable.sol`
     - `python -m omni defi tvl aave`
     - `python -m omni robot run "go to the kitchen and find the red cup" --sim`
     - daemon start + `/health`, `/v1/chat`, `/crypto/exploits`, `/robot/parse`

5. Add no-mock mode tests.
   - Set `OMNI_NO_MOCKS=1`.
   - Assert no `MockProvider`, pseudo-embedding, seeded/cached crypto data, synthetic token safety, or placeholder voice output is used.

## Suggested Order

1. Phase 0: correctness gates.
2. Phase 1: remove fake UI paths.
3. Phase 11 baseline: tests/CI/smoke so regressions are caught.
4. Phase 3 provider hardening.
5. Phase 4 memory/RAG.
6. Phase 2 voice, because users feel it immediately.
7. Phase 5 continuous work.
8. Phase 7 crypto real data.
9. Phase 8 Electron packaging.
10. Phase 6 robotics hardware and RDT, because it needs external hardware/GPU/ROS setup.
11. Phase 9 auth/safety before remote exposure.
12. Phase 10 MCP/OpenClaw polish.

## First Implementation Sprint

Sprint 1 should be small but high leverage:

1. Remove/replace non-ASCII CLI output so Windows smoke tests pass.
2. Add `get_protocol()` wrapper and fix all imports.
3. Fix `api.exploots`, `interval_sec`, and Electron daemon args.
4. Add `/robot/fk`, `/crypto/defi/iloss`, `/crypto/token-safety`, `/crypto/primitives`.
5. Wire frontend to those endpoints.
6. Fix robot executor no-path/final-state bugs.
7. Fix reentrancy regex for `.call{value: ...}`.
8. Add the first `tests/` set covering exactly those fixes.

That sprint removes the most embarrassing pretending and gives the project a test harness before deeper provider/robotics work starts.
