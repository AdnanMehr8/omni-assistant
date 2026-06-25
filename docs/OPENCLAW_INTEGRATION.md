# OPENCLAW INTEGRATION — OMNI-ASSISTANT v1.0

> How OMNI surfaces its crypto + robotics + jobs tools to OpenClaw (and any
> other MCP client) as a **peer runtime**.

OpenClaw (formerly Clawdbot / Moltbot / Warelay) is a TypeScript/Node.js
personal AI gateway you run on your own devices. It is *not* a component
OMNI replaces; it's a *peer* OMNI talks to over the **Model Context Protocol**.

---

## 1. Architecture

```
┌──────────────────┐                  ┌──────────────────────────┐
│  OpenClaw        │   stdio / HTTP  │  OMNI MCP server          │
│  (Node gateway)  │ ───────────────▶ │  python -m omni mcp serve │
│  plugins /       │                  │  (15+ tools)              │
│  channels / UI   │                  └────────────┬─────────────┘
└──────────────────┘                                │
                                                    │ tool calls
                                                    ▼
                                          ┌──────────────────────┐
                                          │  OMNI core            │
                                          │  · crypto (analyze…)  │
                                          │  · robot (parse/run)  │
                                          │  · jobs (create/list) │
                                          │  · memory (RAG)       │
                                          └──────────────────────┘
```

Two ways to integrate:
1. **MCP server** (recommended) — OMNI as a long-lived stdio child of OpenClaw.
2. **Plugin descriptor** — `omni openclaw export` writes a `openclaw.plugin.json`
   that mirrors the OpenClaw manifest format (so a future install path can
   import it as a plugin package).

---

## 2. MCP server

### 2.1 Tool surface (15 tools)

**Crypto (6):**
- `omni_crypto_exploit_search` — `ExploitDB.search(root_cause?, protocol?, chain?)`
- `omni_crypto_contract_analyze` — `analyze_contract(source)`
- `omni_crypto_defi_iloss` — `iloss(ratio)`
- `omni_crypto_defi_tvl` — `decompose_tvl(get_protocol(name))`
- `omni_crypto_token_safety` — `score_token(mint_info)`
- `omni_crypto_primitives_recommend` — `recommend(task)`

**Robotics (5):**
- `omni_robot_parse` — `CommandParser.parse(text)`
- `omni_robot_run` — `run_mission(text, sim=True)`
- `omni_robot_fk` — `MathLib.fk(arm, joints)`
- `omni_robot_ik` — `MathLib.ik(arm, target, initial?)`
- `omni_robot_plan` — `plan(from, to, algo="astar")`

**Jobs (3):**
- `omni_jobs_create` — `JobStore.create(name, task, cron?, interval?, params?)`
- `omni_jobs_list` — `JobStore.list()`
- `omni_jobs_cancel` — `JobStore.cancel(id)`

**Daemon (1):**
- `omni_health` — same as `GET /health`

### 2.2 OpenClaw config snippet

```yaml
# OpenClaw config (or `mcp_servers:` in `extensions/`)
mcp_servers:
  omni:
    command: python
    args: ["-m", "omni", "mcp", "serve"]
    env:
      OMNI_LIVE: "0"   # 1 to use real provider keys
```

After this, OpenClaw auto-spawns OMNI as a child process. The Control UI's
tool palette will show all 15+ `omni_*` tools.

### 2.3 HTTP transport (alternative)

```yaml
mcp_servers:
  omni-http:
    type: http
    url: "http://127.0.0.1:8001/sse"   # when running `omni mcp serve --http :8001`
```

Requires the `mcp` Python SDK to be installed (it is, by default in v1.0).

---

## 3. Plugin descriptor export

`omni openclaw export --out dist/openclaw-plugin` produces:

```
dist/openclaw-plugin/
  provider.json     # provider catalog (mirrors extensions/openai/openclaw.plugin.json)
  memory.json       # memory + dreaming (mirrors extensions/memory-core/openclaw.plugin.json)
```

### 3.1 Why export vs import

- **Today:** OpenClaw is JS-only. There is no Python loader.
- **Tomorrow:** when an OpenClaw Python loader lands, these descriptors
  become install artifacts.
- **Always:** they're a stable, readable contract describing OMNI's surface.

### 3.2 Schema reference

Both files follow the openclaw manifest convention:

```jsonc
{
  "id": "omni-providers",        // required
  "kind": "provider",            // provider | memory | tool | channel | ...
  "version": "0.1.0",
  "activation": { "onStartup": true, "ifEnv": "OMNI_OPENCLAW=1" },
  "enabledByDefault": false,
  "providers": ["nvidia_nim", "groq", ...],
  "modelSupport": { "modelPrefixes": ["nvidia/", "groq/", ...] },
  "setup": { "providers": [{ "id": "...", "envVars": ["NVIDIA_NIM_API_KEY"] }] },
  "contracts": { "providerCatalog": true, "routerBridge": true, "rateLimitAware": true }
}
```

See `openclaw-main/extensions/openai/openclaw.plugin.json` for the
canonical shape.

---

## 4. Verifying the integration

```bash
# 1. Start the OMNI MCP server (stdio).
python -m omni mcp serve

# 2. In a separate terminal, smoke-test it with a small Python MCP client.
python -c "
import asyncio
from mcp import ClientSession, StdioServerParameters

async def main():
    p = StdioServerParameters(command='python', args=['-m','omni','mcp','serve'])
    s = ClientSession(p)
    await s.initialize()
    tools = await s.list_tools()
    print([t.name for t in tools])
    r = await s.call_tool('omni_crypto_primitives_recommend', {'task': 'password storage'})
    print(r)

asyncio.run(main())
"
```

Expected: 15+ tool names listed; recommendation returns Argon2/scrypt/PBKDF2.

---

## 5. Limitations (v1.0)

- **No streaming notifications over MCP** for long-running robot missions.
  The executor blocks until done. (Roadmap: add MCP `notifications/` for
  state-streaming.)
- **No JSON-RPC daemon bridging** — the MCP server talks directly to
  OMNI's Python subsystems; it does not forward to `POST /rpc`.
- **OpenClaw "kind: mcp" plugins** are not yet a thing in OpenClaw's
  plugin manifest format; we use the `command+args` pattern (which is).
