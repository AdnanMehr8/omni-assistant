"""Sprint 1.6: reentrancy regex variants.

The contract analyzer must catch the canonical `.call{value:..}("")`
reentrancy pattern, not just the older `msg.sender.send()` form.
"""
from __future__ import annotations

from omni.tools.crypto.contract_analyzer import (
    _REENTRANCY_PATTERN,
    _REENTRANCY_PATTERN_SIMPLE,
    analyze_contract,
)


# Minimal vulnerable-with-balance-decrement snippet. The full Vulnerable.sol
# also has missing_access_control and tx_origin findings, so the cumulative
# risk_score is >80 — that's the contract our suite asserts on.
VULNERABLE = """
pragma solidity ^0.7.6;
contract Vulnerable {
  mapping(address => uint) public bal;
  function withdraw() public {
    uint amt = bal[msg.sender];
    (bool ok,) = msg.sender.call{value: amt}("");
    bal[msg.sender] = 0;
  }
  function setOwner(address _) public {}
  function emergencyWithdraw() public {}
  function auth() public { require(tx.origin == owner); }
}
"""


def test_simple_regex_matches_call_with_value():
    assert _REENTRANCY_PATTERN_SIMPLE.search(VULNERABLE) is not None


def test_classic_regex_still_matches():
    """Original regex should still match the canonical pattern."""
    assert _REENTRANCY_PATTERN.search(VULNERABLE) is not None


def test_analyze_flags_reentrancy():
    r = analyze_contract(VULNERABLE)
    rules = {f["rule"] for f in r.get("findings", [])}
    assert "reentrancy" in rules
    # The full vulnerable-with-missing-access snippet scores >=80 (HIGH
    # reentrancy + HIGH missing_access × 3 + MED tx_origin).
    assert r["risk_score"] >= 80
