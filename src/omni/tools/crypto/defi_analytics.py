"""DeFi analytics — port of defi.md function signatures.

Implements:
  iloss(ratio, numerical=False)              — impermanent loss
  compare(days, var_A, var_B, rw_pool_A, ...) — strategy compare
  farmSimulate(tokens, apr)                  — farm simulation
  geckoPrice(ids, currencies)                — CoinGecko wrapper (live or cached)
  getProtocol(name)                          — DefiLlama wrapper (live or cached)

All live calls use the `requests` library with short timeouts and gracefully
fall back to cached/sample data on network error. Never raises.
"""
from __future__ import annotations

import math
from typing import Iterable

import requests


# -----------------------------------------------------------------------------
# iloss — closed-form constant-product IL formula
# -----------------------------------------------------------------------------

def iloss(ratio: float, numerical: bool = False):
    """Constant-product AMM impermanent loss at price ratio `ratio`.

    `ratio = new_price / old_price`. Returns IL as a *positive* percent
    (i.e. "you lost 5.7%" — value 0.057).
    """
    if ratio <= 0:
        raise ValueError("ratio must be > 0")
    # IL = 2*sqrt(r)/(1+r) - 1; iloss_pct = -IL.
    v = 2 * math.sqrt(ratio) / (1 + ratio) - 1
    il_pct = -v  # positive number = loss
    if numerical:
        return il_pct
    return f"{il_pct * 100:.2f}%"


# -----------------------------------------------------------------------------
# compare — naive Hodl vs Staking vs Farming over `days` (defi.md port)
# -----------------------------------------------------------------------------

def compare(days: int, var_A: float, var_B: float,
            rw_pool_A: float, rw_pool_B: float, rw_pool_AB: float,
            fees_AB: float) -> dict:
    """Return {'hodl': ..., 'stake': ..., 'farm': ...} end-of-period values.

    All rates are daily fractions (e.g. 0.001 = 0.1% per day).
    """
    if days < 0:
        raise ValueError("days must be >= 0")
    # price moves
    pA = (1 + var_A) ** days
    pB = (1 + var_B) ** days
    # 50/50 baseline
    hodl = 1.0 * pA / 2 + 1.0 * pB / 2
    # staking — single-asset reward only
    stake = 0.5 * (1 + rw_pool_A) ** days + 0.5 * (1 + rw_pool_B) ** days
    # farm — LP with impermanent loss + LP rewards + fees
    # IL for a 50/50 pool over the same ratio:
    ratio = (pA / pB) if pB > 0 else 1.0
    il_factor = 2 * math.sqrt(ratio) / (1 + ratio)  # < 1 → loss
    farm = 1.0 * il_factor * (1 + rw_pool_AB + fees_AB) ** days
    return {"hodl": round(hodl, 6),
            "stake": round(stake, 6),
            "farm": round(farm, 6)}


# -----------------------------------------------------------------------------
# farmSimulate — single-asset staking yield projection
# -----------------------------------------------------------------------------

def farmSimulate(tokens: float, apr: float) -> dict:
    """Project one year of compounding rewards at APR."""
    daily = (1 + apr) ** (1 / 365)
    final = tokens * (daily ** 365)
    return {"principal": tokens, "apr": apr,
            "year_end_value": round(final, 6),
            "yield": round(final - tokens, 6)}


# -----------------------------------------------------------------------------
# CoinGecko / DefiLlama wrappers — live with cached fallback
# -----------------------------------------------------------------------------

_TIMEOUT = 5.0
_CACHED_PRICES: dict[str, dict] = {
    "bitcoin": {"usd": 60000.0},
    "ethereum": {"usd": 3000.0},
    "solana":   {"usd": 150.0},
}
_CACHED_PROTOCOLS: dict[str, dict] = {
    "aave":  {"chain": "Ethereum", "category": "Lending",
              "tvl": 11_000_000_000.0,
              "staking": 1_500_000_000.0, "pool2": 200_000_000.0,
              "borrowed": 7_500_000_000.0, "ownTokens": 50_000_000.0},
    "curve": {"chain": "Ethereum", "category": "DEX",
              "tvl": 2_500_000_000.0,
              "staking": 0.0, "pool2": 800_000_000.0,
              "borrowed": 0.0, "ownTokens": 0.0},
    "uniswap": {"chain": "Ethereum", "category": "DEX",
                "tvl": 4_500_000_000.0,
                "staking": 0.0, "pool2": 0.0,
                "borrowed": 0.0, "ownTokens": 0.0},
}


def geckoPrice(ids: Iterable[str], currencies: Iterable[str] = ("usd",)) -> dict:
    """Return {id: {currency: price}}. Live CoinGecko with cached fallback."""
    ids = list(ids); currencies = list(currencies)
    out: dict[str, dict] = {}
    try:
        r = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": ",".join(ids), "vs_currencies": ",".join(currencies)},
            timeout=_TIMEOUT,
        )
        if r.status_code == 200:
            return r.json() or out
    except Exception:
        pass
    # Cached fallback
    for i in ids:
        if i in _CACHED_PRICES:
            out[i] = {c: _CACHED_PRICES[i].get(c, 0.0) for c in currencies}
    return out


def getProtocol(name: str) -> dict:
    """Return DefiLlama-style protocol info. Live with cached fallback.

    Live endpoint: https://api.llama.fi/protocol/<slug>
    """
    slug = name.lower().strip()
    try:
        r = requests.get(f"https://api.llama.fi/protocol/{slug}", timeout=_TIMEOUT)
        if r.status_code == 200:
            j = r.json()
            # DefiLlama returns {chainTvls: {Ethereum: {tvl: [...]}, ...}, tokensInUsd: [...], ...}
            # We surface the simple form.
            return {
                "name": j.get("name", name),
                "chain": j.get("chain", j.get("chainTvls", {}).keys().__iter__().__next__()
                              if j.get("chainTvls") else ""),
                "category": j.get("category", ""),
                "tvl": (j.get("currentChainTvls") or {}).get("Ethereum", 0.0),
                "staking": 0.0, "pool2": 0.0,
                "borrowed": 0.0, "ownTokens": 0.0,
            }
    except Exception:
        pass
    return _CACHED_PROTOCOLS.get(slug, {})


def get_protocol(name: str) -> dict:
    """Canonical snake-case alias for `getProtocol` (Sprint 1.2)."""
    return getProtocol(name)
