# MOCKS & REAL-WORLD GAPS — OMNI-ASSISTANT v0.1

> Every place in the codebase that uses a stand-in for a real system,
> and what swapping the stand-in out for the real thing would require
> (libraries, services, hardware, money, or legal review).

Each row is honest about **what it currently is** vs **what the real
production version needs**. No marketing-speak.

---

## A. LLM providers (9 live adapters are "real"; Mock is the only fake)

The 9 live provider adapters (NVIDIA NIM, Groq, Together, Fireworks, Google
AI, OpenRouter, Hugging Face, Replicate, Cloudflare) **are real**. They make
actual HTTP calls to those providers' APIs. To use them you need:

| What | Cost | Where |
|---|---|---|
| An account at each provider | Free tier for most | https://groq.com, https://build.nvidia.com, etc. |
| An API key | Free (rate-limited) | Each provider's dashboard |
| The provider's `base_url` to be reachable from your host | Your network egress | (we already hardcoded these) |
| Compliance with each provider's TOS | Legal | You are responsible, not us |

So this part is **not really mock**. What's mock is only `MockProvider`, which
exists so the system runs with zero accounts and zero network.

---

## B. Mocks in the providers themselves

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/providers/mock.py` | Whole thing — returns canned answers | This is the fallback. Real work goes to the 9 live adapters above. |
| `src/omni/providers/nvidia_nim.py` | Body shape assumes OpenAI-compatible `/chat/completions` | NVIDIA NIM's vision models may need a different request shape (multi-part content with image_url). No tool-use yet. |
| `src/omni/providers/google_ai.py` | Translates to Gemini `contents` shape by hand | No support for Gemini 2.x's `systemInstruction` field, no tool calling, no function-calling, no JSON-mode. |
| `src/omni/providers/huggingface.py` | Sends the last user message only | HF Inference API is per-model; we don't switch the URL per model. Real version needs model-specific endpoint logic. |
| `src/omni/providers/replicate.py` | Sends a prediction; doesn't poll for completion | We return immediately, not after the image is generated. Real version needs to poll the prediction URL until status=succeeded. |
| `src/omni/providers/cloudflare.py` | Hits `@cf/meta/llama-3.1-8b-instruct` only | No model-routing; no embeddings; no streaming. |

---

## C. Embeddings

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/memory/embeddings.py` | **Always** falls back to a deterministic SHA256-seeded pseudo-embedding if sentence-transformers isn't installed. | The mock is intentional. With `pip install -e .[memory]` you get the real `all-MiniLM-L6-v2` (384-dim). Note: real embeddings are still **local CPU** — fine for thousands of observations, slow for millions. For scale, swap in OpenAI `text-embedding-3-small` (API call) or a hosted vector DB. |
| `src/omni/memory/store.py` ChromaDB path | The chroma branch is **gated** behind `chroma_path is not None`. If you don't set `OMNI_CHROMA_PATH`, only SQLite+FTS5 is used. | Real chromadb needs `pip install -e .[memory]` AND a writable `data/chroma/` directory. **Also:** chromadb on Python 3.14 is still rough (no official wheel for 3.14 as of 2026-06); falls back to source build. |
| Dual-write atomicity | SQLite write first, then chroma. If chroma write fails, the observation is in SQLite only — **no rollback.** | Real version needs an outbox table or a saga pattern. Not implemented. |

---

## D. Vector search / RAG

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/memory/search.py` | The vector branch is only used if `chroma_collection is not None`. With the mock embedding, vector similarity is meaningless (SHA256-seeded noise). | With real embeddings + real chromadb, the reranking works. With ~10⁴ observations on CPU, expect ~50ms per query. |
| Progressive disclosure | A 500-token budget is hard-coded. | Real version: per-prompt budget based on the model's context window. |
| Token estimator | `len(text) // 4` is a guess. | Real version: per-model tiktoken (Python 3.14 may need a source build for `tiktoken`; on 3.13 use `pip install tiktoken` directly). |

---

## E. Multimodal

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/modal/processors.py` TextProcessor | Real — calls `_deterministic_embed` (SHA256-seeded). The "real" version of a text processor is just an embedder, so this is fine. | Swap in real sentence-transformers. |
| `src/omni/modal/processors.py` VisionProcessor | **Mock** — returns SHA256-seeded vector of byte-length. No actual CV. | Real: a vision-language model (CLIP, BLIP-2, or a VLM endpoint). For `omni_vision`, you'd POST the image to a model that takes multimodal input (GPT-4o, Gemini 1.5 Pro, Claude 3.5 Sonnet). |
| `src/omni/modal/processors.py` VoiceProcessor | **Mock** — same SHA256 trick. No actual STT. | Real: Whisper (local via `faster-whisper` package) or a cloud STT API (Deepgram, AssemblyAI, Google Speech, AWS Transcribe). **We documented this as a known gap in MASTER_TEST_PLAN.md §10.** |
| `src/omni/modal/processors.py` VideoProcessor | **Mock** — same SHA256 trick. No actual video understanding. | Real: a video-capable VLM (Gemini 1.5 Pro accepts video input natively; or extract frames + run a VLM on the frames). |

The voice gap is the biggest user-facing one — the WebRTC mic button in the
frontend captures audio but the daemon returns "[voice transcription not
yet implemented]".

---

## F. Hardware profiler

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/hardware/profiler.py` `_measure_network` | If offline, returns `0.0` (not a real measurement). If online, the "speed" estimate is `8.0 / 1024 / dt` over 1 KB — a **very rough** proxy, not real throughput. | Real: `speedtest-cli` or a small multi-MB download. Marked as a heuristic in the docstring. |
| `src/omni/hardware/profiler.py` `_detect_gpu` | Uses torch if available. If torch is missing, returns `False, 0.0` even if you have an NVIDIA GPU. | Install `torch` (e.g. `pip install torch --index-url https://download.pytorch.org/whl/cu121`). |
| `src/omni/hardware/profiler.py` Mode thresholds | The hard-coded ram/gpu thresholds (`<4` → cloud_only, `>=32` → fully_local) are rough heuristics. | Real: per-model requirements differ (Llama-3.1-8B fits in 16GB RAM; 70B needs 64GB+). A future version could expose a per-model `requirements` table. |

---

## G. Token bucket / circuit breaker / health monitor

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/ratelimit/token_bucket.py` | Real — standard token-bucket. | Nothing. |
| `src/omni/ratelimit/circuit_breaker.py` | Real — standard 3-state. | Nothing. |
| `src/omni/ratelimit/health.py` | Mock for **live** providers — it pings `provider.base_url` (a base URL, not a health-check endpoint), and treats 200/401/403 as "endpoint reachable". | Real: per-provider health-check endpoint (e.g. NVIDIA NIM has `/v1/health/ready`; some don't have any). The current code is best-effort and will report "healthy" for endpoints that exist but are 401. |

---

## H. Continuous work (Celery + Redis)

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/work/celery_app.py` | Real — uses Celery. But Celery **only functions when Redis is up**. If Redis is down, the worker exits; the daemon still serves REST. | This is intentional (graceful degrade). Real production: a real broker (Redis, RabbitMQ, SQS). |
| `src/omni/work/tasks.py` `health_ping_task` | Constructs provider classes from a hard-coded map. The map is brittle: if you add a new provider, you must update this function. | Real: dynamic discovery via `ProviderRegistry.load()`. Refactor. |
| `src/omni/work/tasks.py` `crypto_scan_task` | Reads a single file path. | Real: directory walk + per-file dedup + multi-file reports. |
| `src/omni/work/tasks.py` `chat_task` | Calls `r.chat(...)` once. Doesn't stream. | Real: streaming + WebSocket broadcast to the user. |
| `src/omni/work/tasks.py` `memory_maintenance_task` | Evicts 50 "none" feedback rows. | Real: also re-embed observations whose embedding is stale, promote frequently-accessed ones to long-term, dedupe near-duplicates. |
| `src/omni/work/tasks.py` `reembed_task` | Stub — always returns `{"reembedded": 0}`. | Real: the actual re-embed pipeline. |
| `src/omni/work/scheduler.py` `sync_jobs_into_beat` | Loads from JobStore and writes to `app.conf.beat_schedule`. The merge is one-shot at startup — new jobs created later via REST don't appear in beat until restart. | Real: a small watch loop (every 60s) that re-syncs; or, instead of celery-beat, build a custom in-process scheduler that pulls from JobStore. The latter is what most "long-running" SaaS systems do. |
| `src/omni/work/retry.py` | Real — exp backoff with jitter. | Nothing. |

---

## I. Robotics (the biggest "we have working code, but it's not the real thing" section)

### I.1 NL command parser

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/robotics/command_parser.py` | Pure regex (`go to`, `pick up`, `find`). Doesn't understand "grab me a red cup in the kitchen" as anything more than two regex hits. | Real: an LLM (via the router) that emits a structured `MissionPlan` JSON. We have the contract; the integration is one `chat` call away. |

### I.2 World + planning

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/robotics/world.py` `World.kitchen_layout` | A fixed 40×40 grid with hard-coded walls and obstacles. | Real: a real occupancy grid from a SLAM pipeline (e.g. RTAB-Map, ORB-SLAM3) or a static map file. |
| `src/omni/robotics/world.py` A* | Real — implementation is correct. | A real version would use the `nav_msgs/OccupancyGrid` → grid conversion. |
| `src/omni/robotics/world.py` D* Lite | Marked "D* Lite simplified" in the docstring — it's actually A* re-run after adding one obstacle. | Real: the actual D* Lite incremental algorithm (LPA* / D* Lite proper). |
| `src/omni/robotics/planning/local_planner.py` DWA | A simple P-controller, **not full DWA**. The dynamic window search loop is omitted. | Real: full DWA — search over (v, ω) samples in the dynamic window, score each, pick best. ~30 lines. |
| `src/omni/robotics/planning/tracker.py` | Real — standard move-to-pose + pure-pursuit. | Nothing (these are textbook). |

### I.3 Kinematics + dynamics

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/robotics/kinematics/math_lib.py` | A working subset of Modern Robotics in pure NumPy. **FK, IK (Newton-Raphson), Jacobian, joint trajectory are real.** | For code that needs the full Modern Robotics library (MassMatrix, GravityForces, ComputedTorque with full Newton-Euler), install the upstream package and import — function names match. |
| `src/omni/robotics/kinematics/dynamics.py` | **Stubs.** `forward_dynamics` and `computed_torque` are simplified to a linear damping model. | Real: import the full `modern_robotics` library. The signature we expose matches its API. |
| `src/omni/robotics/localization/ekf.py` | Real EKF implementation (predict + update). | Real version needs wheel-encoder odometry + GPS/landmark observations in a ROS2 node. |

### I.4 ROS2 bridge

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/robotics/ros_bridge.py` | The class is real; the publisher works. **But `rclpy` is not a default dep** (Python 3.14 has no official wheel for rclpy as of 2026-06). | Real: `apt install ros-humble-rclpy` + `source /opt/ros/humble/setup.bash`. Or use `ros2py` as a workaround. |
| `src/omni/robotics/rdt_policy.py` | The class is real; `encode_instruction` and `step` raise `RdtNotAvailable` until `OMNI_RDT=1` + a real checkpoint. | Real: install the RDT-1B deps (torch + diffusers + transformers + accelerate), download the 1B checkpoint (~2 GB), set `RDT_CHECKPOINT_PATH`. GPU required. |
| `src/omni/robotics/executor.py` | Wires plan → planning → simulator step. Real. | Real version: swap `simulator.step` for `ros_bridge.publish_cmd_vel` + the EKF. Already abstracted. |

---

## J. Daemon (FastAPI)

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/daemon/server.py` | Real FastAPI app. | Nothing structural. Production: TLS termination (via reverse proxy), per-tenant rate limiting, OAuth. |
| `src/omni/daemon/lifecycle.py` `start_health_monitor` | Pings every 300s. On connection error opens the breaker. Mock for live providers (no real health endpoint). | Real: per-provider health endpoint + exponential backoff between pings + per-region health. |
| `src/omni/daemon/lifecycle.py` `start_scheduler_in_process` | Spawns `omni worker` and `omni beat` as child processes. Naive — no supervision. | Real: a real process supervisor (systemd, supervisord, k8s), or run each in its own container. |
| `src/omni/daemon/ws_handler.py` | Real WS handler. | Real: auth tokens per WS connection. Currently anyone who can reach the port can connect. |
| `src/omni/daemon/rest.py` `ChatRequest` | No auth. Anyone with `:8000` access can call. | Real: API key / OAuth per request. |
| `src/omni/daemon/jsonrpc.py` | Real JSON-RPC 2.0. | Real: per-method rate limiting; MCP `notifications/` for streamed conversation events. |
| `src/omni/daemon/rest.py` `/jobs` endpoints | No auth, no tenant scoping. | Real: per-tenant JobStore (Postgres recommended over SQLite for multi-tenant). |

---

## K. Web frontend (React/Vite)

| File | What is mock | What the real version needs |
|---|---|---|
| `frontend/src/chat/ChatPanel.tsx` | The mic button is wired but the actual voice transcription is a known gap. | Real: a STT integration in the daemon (see §E above). |
| `frontend/src/crypto/CryptoPanel.tsx` "Token" tab | The score is generated by the LLM. The LLM might be wrong. | Real: fetch the actual on-chain mint_info via `spl-token` accounts (or `getAccountInfo` via the Helius/Solana RPC), then call `score_token(mint_info)` directly. |
| `frontend/src/canvas/DesignCanvas.tsx` | Fabric.js canvas is real; AI palette is real. | Real: a real Canva/Adobe integration for direct publish (see spec §4.1). |
| `frontend/src/editor/CodeEditor.tsx` | Monaco + iframe preview + AI fix. Real. | Real: deploy-to-Netlify/Vercel button (see spec §4.2). |
| `frontend/src/robotics/RoboticsPanel.tsx` "FK via router" | The button calls the LLM and parses its JSON. LLM may hallucinate an FK matrix. | Real: call `omni robot fk` CLI / `POST /robot/fk` RPC instead of going through the LLM. |

---

## L. Electron desktop shell

| File | What is mock | What the real version needs |
|---|---|---|
| `electron/main.ts` `tray` | **Tray is silently skipped if `assets/tray.png` is missing.** Add a real icon. | Real: ship `tray.png` (16x16 / 32x32), `icon.ico` (Win), `icon.icns` (Mac), `icon.png` (Linux 256x256+). |
| `electron/main.ts` `daemonUp` | Polls `GET /health` with 800ms timeout. | Real: a Unix socket / named pipe check (faster + no HTTP). |
| `electron/main.ts` autostart | **Not implemented.** | Real: write a `launchd` plist (mac), `.desktop` + autostart `.desktop` (Linux), registry Run key (Win). |
| `electron/electron-builder.yml` icon | All paths point to `assets/icon.{ico,icns,png}` which don't exist. | Real: provide the icon files. |

---

## M. Memory store

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/memory/sqlite_store.py` | Real. | Production: swap to Postgres + pgvector for multi-user scale. WAL mode is set, but no per-row encryption-at-rest. |
| `src/omni/memory/curator.py` | Real regex-based filter. | Real: an LLM-based curator that decides more intelligently what's worth remembering. |
| `src/omni/memory/taxonomy.py` | Enums only — not enforced. | Real: wire `observation_type` + `observation_concept` into the SQLite store + add a CLI `omni memory show <hash>` to display them. |

---

## N. MCP server (peer to OpenClaw)

| File | What is mock | What the real version needs |
|---|---|---|
| `src/omni/mcp/server.py` | The stdio JSON-RPC transport is **hand-rolled** (we didn't trust the mcp SDK's stdio for v0.1). | The official `mcp` SDK works for the HTTP transport (used when `--http` is passed). The stdio transport is minimal but correct. Real version: switch both transports to the official SDK. |
| `src/omni/mcp/tools.py` `omni_robot_run` | Returns a `{"log": [...]}` — does not stream state. | Real: MCP `notifications/` to stream mission state changes to the peer runtime. |
| `src/omni/mcp/tools.py` | No tool for memory get/search. (Memory reads happen via the LLM `enhance_prompt` path, not as a discrete tool.) | Real: add `omni_memory_search` + `omni_memory_record_decision` as discrete tools. |

---

## O. Continuous integration / build

| What's missing | Why it matters |
|---|---|
| CI workflow (`.github/workflows/ci.yml`) | We have no automated tests; every smoke test in TESTING_GUIDE.md is manual. |
| Real icon assets (`.ico`, `.icns`, `.png`) | The Electron build is unbuildable until these ship. |
| A pre-commit hook running `ruff` | Style is already ruff-configured in `pyproject.toml` but not enforced. |
| `tests/` directory | There is no `tests/`. Every test in MASTER_TEST_PLAN §4/§7 is currently a smoke test you run by hand. |
| A pinned `chromadb` version | ChromaDB is in `requirements.txt` but its Python 3.14 wheel may be missing; we marked it optional. |
| `tiktoken` | Real token counts are estimated (`len // 4`). Adding `tiktoken` would give exact counts. |

---

## P. The single biggest "mock the user would actually feel"

| Surface | Current state | What the user notices |
|---|---|---|
| **Chat "voice" button** | Captures audio, returns "[voice transcription not yet implemented]". | Looks broken. Highest priority user-visible gap. |
| **`omni status` for live providers** | Says "needs key" or "live". | For unconfigured live providers, no health pings — but that's a "you haven't set a key" message, not a bug. |
| **Hardware robotics flow** | Stubs everywhere (gated by `OMNI_ROS=1`/`OMNI_RDT=1`). | The user *expects* a real robot to move. They won't, unless they set those env vars. **This is a feature flag, not a bug.** |
| **Crypto "Token safety" tab in the web UI** | Goes through the LLM to score. | The LLM might return a hallucinated score. **For real use, the web UI should POST to `/jobs` to enqueue an on-chain fetch, or use a direct `score_token` call, not the LLM round-trip.** |

---

## Q. Summary — the 1-line checklist

If you only fix one thing per category, fix:

1. **Voice** — add Whisper (local `faster-whisper`) or Deepgram; wire the WebRTC mic → STT → router chain.
2. **Embeddings** — `pip install -e .[memory]` for sentence-transformers (the mock already falls back gracefully).
3. **Redis** — `docker run -d -p 6379:6379 redis:7` to enable `omni worker` / `omni beat`.
4. **Electron icons** — drop real `icon.ico`/`icon.icns`/`icon.png`/`tray.png` into `electron/assets/`.
5. **Live providers** — set `OMNI_LIVE=1` + at least one key in `.env`.
6. **Continuous work** — implement per-tenant scoping + the `omni_jobs_cancel` actually-revokes-running-task semantics (currently best-effort).

Everything else is "the spec is complete; the v0.1 mocks are intentional and documented in MASTER_TEST_PLAN §10".
