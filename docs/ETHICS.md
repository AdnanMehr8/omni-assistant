# ETHICS — OMNI-ASSISTANT v1.0

> Responsible-use guardrails for the crypto, robotics, and AI capabilities in OMNI.
> This is a written contract; not opt-in. All contributions must comply.

---

## 1. Crypto & Security — responsible use

### 1.1 What OMNI ships (and what it explicitly does NOT ship)

| Shipped (in scope, defensive) | NOT shipped (out of scope, offensive) |
|---|---|
| Static-analysis vuln detection | Live MEV / front-running bots |
| DeFi analytics (IL, TVL decomposition) | Sandwich / oracle manipulation exploits |
| Exploit **catalog** for education (DeFiHackLabs schema) | Exploit **execution** |
| Token-safety **scoring** (mint authority checks) | Token-launch or pump-and-dump tooling |
| Crypto primitive **recommendation** (KDF, AEAD) | Custom obfuscation or anti-analysis |
| Audit checklists | Bypass of access controls |
| Wallet/contract review templates | Targeted attack plans against named victims |

**Anti-pattern documentation, not generation.** The Solana sniper-bot research
(`Solana_Memecoin_Sniper_Bot.md`, `solana-trade-bot.md`) is used **only** to
recognize and score the *evasions* (mint authority, freeze authority, LP
locked, supply locked). It is never used to build an executor for the same
patterns.

### 1.2 Operator obligations

- Run the `omni scan` / `omni crypto exploits` tools only on contracts you own,
  or contracts you have explicit written authorization to audit.
- The 725-incident DeFiHackLabs catalog is for **post-mortem learning**; do not
  re-run any of those exploits against live contracts.
- The token-safety scorer is **indicative** — it checks 4 mint-authority
  invariants. Real on-chain due diligence requires more.
- Audit checklists are **reminder templates**, not certification.

### 1.3 Privacy

- Memory storage (`SqliteStore`, ChromaDB) is **local-only by default**.
- The `POST /feedback` endpoint stores message_ids + a positive/negative
  flag; never store raw secrets or PII in the `query` field.
- No telemetry. No analytics. No third-party data sharing.

### 1.4 Disclosure

- If you discover a real vulnerability using these tools, follow responsible
  disclosure: notify the project team first; allow 90 days before public
  disclosure; never exploit for gain.

---

## 2. Robotics — responsible use

### 2.1 What OMNI ships (in scope)

- 2D occupancy-grid path planning (A* / D* Lite) + local DWA in a simulator.
- Modern-Robotics math (FK / IK / Jacobian) for arm planning.
- Optional ROS2 hardware bridge (`OMNI_ROS=1`) — requires your own ROS2 install.
- Optional RDT-1B manipulation policy (`OMNI_RDT=1`) — requires GPU + 1B
  checkpoint.

### 2.2 What OMNI does NOT ship (out of scope)

- Autonomous weaponization.
- Persistent surveillance.
- Deception / impersonation of humans in physical space.
- Operation in safety-critical contexts (medical, aviation, nuclear) without
  a qualified human-in-the-loop.

### 2.3 Operator obligations

- The 2D simulator is a **development aid**. Real robots must have a
  qualified safety officer + e-stop + physical barriers.
- ROS2 messages are **commands**, not force. Validate torque/velocity
  limits in your hardware controller — OMNI publishes `cmd_vel` as-is.
- RDT-1B is an **imitation policy**, not a safety controller. Use
  motion-limit clamping at the hardware layer.

### 2.4 NL command parser

The parser is a **deterministic regex heuristic** in v0.1. It does NOT make
truth claims about the world. Always require a human confirmation step
before physical execution.

---

## 3. AI / LLM use — responsible use

### 3.1 Provider keys

- API keys are **user-supplied**; OMNI stores them only in `.env` (process
  env). Never commit `.env` to source control.
- The MockProvider exists so users can try the system with **zero** network
  calls and **zero** provider data sharing. Use it by default.

### 3.2 Memory contents

- The memory store is **plaintext** SQLite + ChromaDB in the project
  directory. Anyone with filesystem access can read it. Don't store secrets.
- The `Curator` is intentionally conservative: trivial queries are
  discarded. The system does not learn from prompts containing high-entropy
  strings (API keys, passwords) by accident — but always check.

### 3.3 Continuous work

- Celery + Redis tasks can run for days or months. Ensure each task is
  idempotent, has a sensible timeout, and is observable via `omni jobs list`.
- The `health_ping_task` exists so silent provider failures are surfaced —
  keep it enabled.

### 3.4 MCP server

- The MCP server exposes crypto + robotics + jobs tools. Any MCP client
  (OpenClaw, Claude Code, etc.) that can launch `python -m omni mcp serve`
  can call those tools with the same permissions as the local user.
- Use process-level isolation (run as a sandboxed user, or in a container)
  if the host is multi-tenant.

---

## 4. OpenClaw peer-runtime

- OMNI is a **peer** to OpenClaw, not a replacement. We surface crypto +
  robotics + jobs tools via MCP; we do NOT replicate OpenClaw's channel
  system, Control UI, or in-process cron.
- The exported `openclaw.plugin.json` descriptors are generated, not
  imported. Treat them as **publishable documentation** of OMNI's surface,
  not as install artifacts (yet).

---

## 5. Reporting concerns

If you encounter an OMNI feature that you think crosses a line, open an
issue with the `ethics` label. We will treat it as a security report and
respond within 7 days.
