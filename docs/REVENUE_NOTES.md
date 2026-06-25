# REVENUE NOTES — OMNI-ASSISTANT v1.0

> Plan only. **No executable code in this doc.** Each phase has a status
> (Implemented / Not Implemented / Out of Scope), a risk flag, and a
> go/no-go checklist before any code is written.

The spec §6 revenue model has three phases. We **intentionally ship no
billing code** in v0.1; this doc is the planning artifact that gates it.

---

## Phase 1 (Month 1-3) — Free, viral growth

### Mechanisms
- Open-source core on GitHub (MIT, see `pyproject.toml`).
- Free tier via provider rotation (`OMNI_LIVE=0` + `MockProvider`).
- Community contributions for tools, integrations.
- Content: YouTube tutorials, dev.to articles, Reddit /r/LocalLLama posts.

### Risks
- **Provider rate-limit abuse:** if too many users pile on a single free
  tier (e.g. 1,000/day on NVIDIA NIM), the project's aggregated usage
  could get rate-limited or key-banned. **Mitigation:** encourage
  users to supply their own keys; document the `OMNI_LIVE=1` flow first.

### Status
- [x] All Phase-1 mechanisms are in place (code, README, packaging).
- [x] `pip install -e .` works without keys.
- [ ] GitHub repo creation: separate, by the user.
- [ ] Content production: external, by the user.

---

## Phase 2 (Month 4-6) — Monetization

### 2.1 Premium API access
- **Mechanism:** users pay for OMNI-branded proxy keys with higher per-key
  quotas.
- **Tech:** multi-tenant key pool, per-tenant token-bucket aggregation, a
  small billing microservice (Stripe / LemonSqueezy).
- **Status:** **Not implemented** in v0.1. Plan only.
- **Risk:** low. No privacy/regulatory red flags.

### 2.2 Hosted version — $9.99/month SaaS
- **Mechanism:** a hosted `omni daemon` per tenant.
- **Tech:** per-tenant daemon process + quota + auth (OAuth, API keys).
- **Status:** **Not implemented** in v0.1.
- **Risk:** multi-tenant data isolation required. **Go/no-go:** if you
  cannot guarantee per-tenant sandboxing, do not ship.

### 2.3 Custom tool marketplace — 20% cut
- **Mechanism:** tool creators publish OMNI tools (e.g. a chain-specific
  analyzer); OMNI takes 20% of paid sales.
- **Tech:** signed tool bundles + reproducible sandbox.
- **Status:** **Not implemented** in v0.1. Plan only.
- **Risk:** supply-chain attacks. **Go/no-go:** require sandboxed execution
  (Daytona-style) before allowing third-party tools; otherwise restrict
  to in-tree code.

### 2.4 Enterprise licensing — white-label
- **Mechanism:** license OMNI to robotics companies / design agencies for
  embedded use.
- **Status:** **Not implemented**. Plan only.
- **Risk:** low.

---

## Phase 3 (Month 7+) — Scale

### 3.1 Crypto integration fees — 0.1% on trades
- **Mechanism:** OMNI routes trades through a partner DEX aggregator and
  takes 0.1% of notional.
- **Status:** **OUT OF SCOPE.** No executable code will be written.
- **Risk (HIGH):** money-transmitter / MSB licensing in most US states +
  EU + UK + many APAC jurisdictions. Operating without registration is a
  federal crime. **Do not implement without counsel.**

### 3.2 Compute marketplace
- **Mechanism:** users with GPUs rent them to users without.
- **Status:** **Not implemented** in v0.1. Plan only.
- **Risk:** similar to cloud-provider status (data center law, ToS
  violations on consumer hardware).

### 3.3 Data licensing — anonymized usage patterns
- **Mechanism:** sell aggregated, anonymized telemetry (e.g. "70% of users
  prefer Groq over Together for code") to AI researchers.
- **Status:** **OUT OF SCOPE.** No executable code will be written.
- **Risk (HIGH):** re-identification is a real problem. Even "anonymized"
  per-user telemetry can be re-identified at p99 if attributes are
  high-dimensional. **Do not implement without a privacy review and an
  opt-out UX.**

---

## Why no Phase-3 code in v1.0

The risk profile (regulatory + privacy) of §6.3 is fundamentally different
from §6.1 + §6.2 (which are normal SaaS). Coding those would require:
- legal review (per-jurisdiction)
- SOC2 / GDPR / CCPA controls
- billing infrastructure
- data-protection impact assessment (DPIA)

None of those are in scope for v1.0, and no AI should suggest adding them
without explicit user direction.

---

## What IS in v1.0

- All code is open source (MIT).
- No telemetry.
- No automatic updates.
- No billing.
- The user pays **only** for the LLM provider keys they choose to set.
