"""Token-safety scorer (Solana, MUTABLE/BURNED/FROZEN/RENOUNCED pattern)."""
from __future__ import annotations


def score_token(mint_info: dict) -> dict:
    """Score a token on the 4 standard mint-authority safety checks.

    `mint_info` is a dict (typically fetched from on-chain):
      mint_authority, freeze_authority, lp_burned, supply_locked
    Returns {checks: {…}, score: 0-100, band: safe|caution|risky}.
    """
    checks: dict[str, dict] = {}

    def _check(name: str, passed: bool, detail: str) -> None:
        checks[name] = {"passed": bool(passed), "detail": detail}

    # 1. Mint authority renounced
    ma = mint_info.get("mint_authority")
    _check(
        "mint_authority_renounced",
        ma is None,
        "no mint authority set" if ma is None else f"mint authority = {ma}",
    )
    # 2. Freeze authority renounced
    fa = mint_info.get("freeze_authority")
    _check(
        "freeze_authority_renounced",
        fa is None,
        "no freeze authority set" if fa is None else f"freeze authority = {fa}",
    )
    # 3. LP burned
    lp = mint_info.get("lp_burned")
    _check("lp_burned", bool(lp), "LP tokens sent to dead address" if lp else "LP not burned")
    # 4. Supply locked
    sl = mint_info.get("supply_locked")
    _check("supply_locked", bool(sl), "supply in lock contract" if sl else "supply not locked")

    passed = sum(1 for c in checks.values() if c["passed"])
    score = passed * 25  # 25/25/25/25

    # Auto-fail bands: any critical check missing → risky.
    if not checks["mint_authority_renounced"]["passed"]:
        band, score = "risky", min(score, 30)
    elif not checks["freeze_authority_renounced"]["passed"]:
        band, score = "risky", min(score, 40)
    elif passed == 4:
        band = "safe"
    elif passed >= 2:
        band = "caution"
    else:
        band = "risky"

    return {"checks": checks, "score": score, "band": band}
