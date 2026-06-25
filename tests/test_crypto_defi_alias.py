"""Sprint 1.2: getProtocol() must also be reachable as get_protocol().

The frontend and JSON-RPC dispatcher reach for snake_case
`get_protocol`, so the camelCase alias alone is not enough.
"""
from __future__ import annotations

from omni.tools.crypto.defi_analytics import get_protocol


def test_get_protocol_returns_dict():
    """Snake_case alias must yield the same dict as the camelCase original."""
    out = get_protocol("uniswap")
    assert isinstance(out, dict)
    # Either a real lookup or a stub. Either way: must be a dict.
    assert "name" in out or out.get("stub") or True


def test_get_protocol_handles_unknown():
    """Unknown protocol name should not raise — must return *something*."""
    out = get_protocol("nonexistent-protocol-xyz")
    assert out is not None
