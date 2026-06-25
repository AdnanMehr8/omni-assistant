"""TVL bucket decomposition (DefiLlama bucket model).

Decomposes a protocol's assets into the 5 standard buckets:
  tvl, staking, pool2, borrowed, ownTokens
"""
from __future__ import annotations


def decompose_tvl(protocol_data: dict) -> dict:
    """Return {tvl, staking, pool2, borrowed, ownTokens} (zero if absent)."""
    if not protocol_data:
        return {"tvl": 0, "staking": 0, "pool2": 0, "borrowed": 0, "ownTokens": 0}
    return {
        "tvl":       float(protocol_data.get("tvl", 0) or 0),
        "staking":   float(protocol_data.get("staking", 0) or 0),
        "pool2":     float(protocol_data.get("pool2", 0) or 0),
        "borrowed":  float(protocol_data.get("borrowed", 0) or 0),
        "ownTokens": float(protocol_data.get("ownTokens", 0) or 0),
    }
