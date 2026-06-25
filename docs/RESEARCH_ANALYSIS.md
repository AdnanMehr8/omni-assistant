# RESEARCH_ANALYSIS — OMNI-ASSISTANT v1.0

> **Inventory of every source we drew from to design OMNI-ASSISTANT.**
> Read alongside `MASTER_TEST_PLAN.md` §3 (architecture map) and §8 (handoff guide).

---

## 1. The corpus (40 sources)

### 1.1 The `research/` folder (35 README dumps)

| # | File | Domain | Lines | One-line description |
|---|------|--------|-------|----------------------|
| 1 | `9router.md` | AI-AGENT | 102 | Local AI router/token-saver proxy (OpenAI-compatible gateway on :20128) for coding CLIs across 40+ providers. |
| 2 | `ai-agent-marketplace.md` | AI-AGENT | 146 | PyPI/npm registry indexing 10,000+ AI agents across 30+ categories (DeepNLP). |
| 3 | `ai-agents-for-beginners.md` | AI-AGENT | 196 | Microsoft's 18-lesson MIT course on building AI agents (MAF + Azure AI Foundry). |
| 4 | `anything-llm.md` | AI-DATA | 165 | Self-hostable RAG workspace ("ChatGPT for your docs") by Mintplex Labs. |
| 5 | `awesome-ai-agent-frameworks.md` | AI-AGENT | 120 | Single-README opinionated ranking of AI agent frameworks (Axioma AI). |
| 6 | `awesome-ai-agents-2026.md` | AI-AGENT | 128 | Curated 2026 awesome-list of 340+ AI agents/tools (CC0). |
| 7 | `awesome-ai-agents.md` | AI-AGENT | 175 | E2B-maintained awesome-list of LLM-powered AI agents (CC BY-NC-SA 4.0). |
| 8 | `awesome-claude-skills.md` | AI-AGENT | 174 | Composio-maintained catalog of 1,000+ Claude Skills (SKILL.md format). |
| 9 | `browser-use.md` | AI-AGENT | 162 | Python lib (v0.13.2) giving LLMs browser-control via a high-level task API. |
| 10 | `claude-mem.md` | AI-AGENT | 152 | Persistent memory-compression plugin for Claude Code sessions. |
| 11 | `CryptoList.md` | CRYPTO/SEC | 56 | CoinPride awesome-list of crypto/blockchain resource links. |
| 12 | `cryptopp.md` | CRYPTO/SEC | 113 | Crypto++ v8.9 C++ crypto library — full primitive catalog. |
| 13 | `daytona.md` | AI-AGENT | 184 | Secure elastic sandbox runtime for AI-generated code execution. |
| 14 | `deer-flow.md` | AI-AGENT | 235 | ByteDance "DeerFlow 2.0" super-agent harness orchestrating sub-agents. |
| 15 | `defi.md` | CRYPTO/SEC | 74 | `pip install defi` Python tools: IL calc, CoinGecko/PancakeSwap wrappers, TVL. |
| 16 | `DeFiHackLabs.md` | CRYPTO/SEC | 104 | 725+ reproduced DeFi exploit PoCs in Foundry (SunWeb3Sec), multi-chain. |
| 17 | `DefiLlama-Adapters.md` | CRYPTO/SEC | 59 | Official DefiLlama TVL adapter repo (1,500+ JS adapters). |
| 18 | `ECC.md` | AI-AGENT (MISLABELED) | 154 | "Everything Claude Code" — AI-agent harness plugin pack (NOT elliptic-curve crypto). |
| 19 | `elasticsearch-definitive-guide.md` | MISC | 73 | Legacy AsciiDoc "Elasticsearch: The Definitive Guide" (1.x/2.x). |
| 20 | `firecrawl.md` | AI-DATA | 203 | Web search/scrape/crawl/extract API for AI apps. |
| 21 | `Front-End-Checklist.md` | WEB/FE | 126 | 385-rule front-end quality system (web + MCP server). |
| 22 | `gemini-cli.md` | AI-AGENT | 211 | Google's Gemini CLI — AI coding agent (OAuth/API-key/Vertex). |
| 23 | `hermes-agent.md` | AI-AGENT | 113 | Nous Research self-improving AI agent with learning loop. |
| 24 | `langchain.md` | AI-AGENT | 224 | LangChain Python monorepo (langchain-core, langchain v1, partner integrations). |
| 25 | `listen.md` | SOL/AI | 127 | `listen-rs` cross-chain AI portfolio-management agent framework. |
| 26 | `n8n.md` | AI-DATA | 100 | n8n workflow-automation platform. |
| 27 | `oh-my-openagent.md` | AI-AGENT | 113 | AI-agent harness plugin for OpenCode (multi-model orchestration). |
| 28 | `open-design.md` | AI-AGENT | 98 | Local-first open-source alternative to Claude Design. |
| 29 | `openssl.md` | CRYPTO/SEC | 101 | OpenSSL v4.1.0-dev — TLS/DTLS/QUIC + crypto lib + FIPS module. |
| 30 | `Prompt-Engineering-Guide.md` | AI-AGENT | 98 | DAIR.AI prompt-engineering guide/site. |
| 31 | `ragflow.md` | AI-DATA | 190 | RAGFlow open-source RAG engine fusing retrieval with agent capabilities. |
| 32 | `ruflo.md` | AI-AGENT | 125 | "Ruflo" (ex-Claude Flow) enterprise agent orchestration. |
| 33 | `Solana_Memecoin_Sniper_Bot.md` | SOL | 126 | Raydium sniper + memecoin pump/volume bot monorepo. |
| 34 | `solana-trade-bot.md` | SOL | 74 | PoC Solana trading bot on Solana Tracker APIs. |

### 1.2 Sibling repos (5)

| # | Folder | One-line description |
|---|--------|----------------------|
| 35 | `codex-main` | OpenAI's Codex: Rust CLI + JSON-RPC app-server protocol + Electron companion (we lift the **architecture pattern**, not the code). |
| 36 | `PythonRobotics-master` | AtsushiSakai's PythonRobotics library — A* / D* Lite / DWA / EKF / SLAM / arm planning / state machines. |
| 37 | `ModernRobotics-master` | Lynch & Park "Modern Robotics" Python/Matlab/Mathematica — FK/IK/Jacobians/dynamics/control. |
| 38 | `awesome-robotics-master` | Awesome-list — ROS / Gazebo / Drake / ViSP / YARP / OpenRAVE. |
| 39 | `RoboticsDiffusionTransformer-main` | THU-ML RDT-1B: 1B-param diffusion policy for manipulation (ROS `agilex_inference.py` = hardware bridge reference). |
| 40 | `openclaw-main` | TypeScript "personal AI gateway" — MCP runtime + plugin SDK (we become a peer). |

---

## 2. Subsystem-to-source mapping (the "what informed what")

| OMNI subsystem | Primary source(s) | Patterns lifted |
|---|---|---|
| **Multi-provider router** | `9router.md`, `langchain.md`, `anything-llm.md` | 3-tier fallback chain; `init_chat_model` registry factory; one-class-per-provider folder; translator pattern. |
| **Rate limiter + circuit breaker** | `9router.md`, `browser-use.md` | Token-bucket capacity/resize; real-time quota tracking; skip-until-reconnect circuit breaker. |
| **Memory (dual-write)** | `claude-mem.md`, `hermes-agent.md`, `ragflow.md` | SQLite+FTS5 + ChromaDB dual-write; `SearchOrchestrator` fan-out→dedup→rerank; progressive disclosure (3-token-tier); curator pattern. |
| **Unified daemon (JSON-RPC)** | `codex-main/codex-rs/app-server-protocol/`, `app-server-daemon/` | `initialize` / `conversation/start` / `tools/list` JSON-RPC method set; `rpc.discover`. |
| **Continuous work (Celery + Redis)** | AnythingLLM Bree+p-queue; standard Celery | `celery_app`, beat schedule from YAML, JobStore in SQLite, retry/ETA/long-running. |
| **Robotics: navigation** | `PythonRobotics-master/PathPlanning/`, `Localization/`, `SLAM/`, `MissionPlanning/` | A* / D* Lite / DWA / EKF / state machine — ported minimally to `omni/robotics/`. |
| **Robotics: math** | `ModernRobotics-master/.../modern_robotics/core.py` | FK/IK/Jacobian/joint-trajectory (subset rewritten in NumPy so no third-party dep). |
| **Robotics: ROS bridge** | `RoboticsDiffusionTransformer-main/scripts/agilex_inference.py` (RosOperator) | `OMNI_ROS=1` flag; graceful disable when rclpy missing. |
| **Robotics: manipulation** | `RoboticsDiffusionTransformer-main/models/rdt_runner.py` | `OMNI_RDT=1` flag; checkpoint-required. |
| **Crypto suite** | `DeFiHackLabs.md`, `DefiLlama-Adapters.md`, `defi.md`, `cryptopp.md`, `openssl.md`, `solana-trade-bot.md` | Exploit DB schema, TVL bucket model, `iloss/compare/geckoPrice/getProtocol`, primitive catalog, token-safety checklist. |
| **Web frontend** | `anything-llm.md` (Express + Vite pattern), `open-design.md` (BYOK proxy), `gemini-cli.md` (two-stage tools) | Vite+React+TS, 6-pane switcher, Fabric.js, Monaco, dark theme. |
| **Electron shell** | `codex-main/codex-rs/cli/src/desktop_app/{mac,windows}.rs` + standard Electron | BrowserWindow + single-instance + tray + native menu + JSON-RPC via preload IPC + protocol handler. |
| **MCP server (v3)** | `openclaw-main/src/mcp/` (channel-server, plugin-tools-serve, tools-stdio-server) | Stdio JSON-RPC + HTTP transport; tool registry with input/output schemas. |
| **OpenClaw descriptor format (v3)** | `openclaw-main/extensions/openai/openclaw.plugin.json`, `extensions/memory-core/openclaw.plugin.json` | `id` / `kind` / `activation` / `modelSupport` / `contracts` / `dreaming`. |
| **Multimodal** | `deer-flow.md` (parallel sub-agents), `gemini-cli.md` (two-stage tools) | Per-modality encoder + weighted-sum fusion + dominant-modality detection. |
| **Prompt patterns** | `Prompt-Engineering-Guide.md` | ReAct / CoT / RAG / Function Calling patterns. |

---

## 3. Critical flags & corrections

These are facts the corpus gets wrong (or labels misleadingly) that the build takes into account:

1. **`ECC.md` is mislabeled.** It's "Everything Claude Code" (AI-agent harness), NOT elliptic-curve crypto. Do not use as crypto reference. Reclassified as AI-AGENT.
2. **`listen.md` is dual-domain** — Solana trading toolkit + AI memory layer (A-mem/mem0). We treat it as a small reference for memory-pattern names; we do not import the Rust code.
3. **`codex-main` is a Rust CLI + JSON-RPC daemon**, NOT an Electron app. The shipped Codex desktop app is a separate repo. We lift the **architecture pattern** (daemon + protocol + desktop_app launcher) — not the code.
4. **`9router.md` numbers** (NIM 10/min, Groq 30/min, Gemini 15/min) are encoded in `config/providers.yaml` as the single source of truth. Easy to update.
5. **Pyodide / WebContainers / sandboxing** — `daytona.md` describes the right pattern; we use it as inspiration for tool execution but do not bring in a sandbox for v0.1 (TODO).

---

## 4. What we did NOT bring in (and why)

- **Quantized local inference (ONNX / GGML / llama.cpp / TensorRT)** — no corpus grounding. Profiler detects hardware; `OMNI_OPENCLAW`-style local endpoints wired via Ollama/LM Studio (from `open-design.md` / `firecrawl.md`).
- **Voice STT/TTS** — no Whisper / speech research in the corpus. Frontend captures audio; backend STT is a documented gap.
- **Revenue §6.3 "data licensing" and "0.1% trade fee"** — privacy + money-transmitter-licensing risks. See `REVENUE_NOTES.md` (no executable code).
- **Live MEV / sniper / pump-bot execution** — used only for `token-safety` scoring and anti-pattern docs (see `ETHICS.md`).

---

## 5. Maintenance

When new research arrives, add rows to §1.1/§1.2, then update §2. Keep the `lock icon` for files that become part of the canonical architecture.

If a new file suggests a pattern that overlaps an existing subsystem, prefer modifying the existing subsystem to the spec. New files = additive only.
