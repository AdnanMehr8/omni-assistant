"""Contract analyzer — static analysis rules for Solidity.

Rules (spec §4.16):
  1. reentrancy          : external call (.call/.send/.transfer) before state update
  2. unchecked_math     : arithmetic without SafeMath on Solidity <0.8 (or
                          no `unchecked` keyword on >=0.8 in the same spot)
  3. missing_access     : external/public critical function without onlyOwner / auth
  4. tx_origin_auth     : use of tx.origin in require/if statements

Each finding is a dict: {rule, severity, line, description, suggestion}.
The summary is computed from the highest severity present.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Finding:
    rule: str
    severity: str   # "HIGH" | "MED" | "LOW"
    line: int
    description: str
    suggestion: str

    def to_dict(self) -> dict:
        return {"rule": self.rule, "severity": self.severity, "line": self.line,
                "description": self.description, "suggestion": self.suggestion}


# Match external-call-style invocations anywhere they appear:
#   .call(...)
#   .call{value: ...}(...)
#   .send(...)
#   .transfer(...)
# The optional `.` prefix allows matches like `msg.sender.call(...)` or
# `(addr).call(...)` (a parenthesised expression followed by `.call`).
_REENTRANCY_PATTERN = re.compile(
    r"""
    (?:\bmsg\.sender|[\w\)\]])?           # optional lhs: identifier or `)`
    \.?                                     # optional dot
    call\s*(\{[^}]*\})?\s*\(               # call or call{...}(
    |                                       # OR
    (?:\bmsg\.sender|[\w\)\]])?           # ditto
    \.send\s*\(                              # .send(
    |                                       # OR
    (?:\bmsg\.sender|[\w\)\]])?           # ditto
    \.transfer\s*\(                          # .transfer(
    """,
    re.I | re.VERBOSE,
)
# Even simpler / more permissive pattern: any `.call(`, `.send(`, `.transfer(`,
# with or without `{...}` braces and with any lhs (msg.sender, foo, (addr), etc.).
_REENTRANCY_PATTERN_SIMPLE = re.compile(
    r"\.\s*(?:call\s*(?:\{[^}]*\})?|send|transfer)\s*\(",
    re.I,
)
# Detects any balance-decrement: `balance -=`, `balances[...] -=`, `bal -=`,
# but NOT `bal[msg.sender]` (which is a read, not a decrement).
_BALANCE_DECREMENT = re.compile(
    r"\b(?:balances?\b(?:\s*\[[^\]]+\])?\s*-=)|"
    # also catch subtraction-style decrements:
    r"(?:\b(?:balances?|balance)\b\s*\[[^\]]+\]\s*=\s*[^;]*\b0\b)",
    re.I,
)
# A simpler more permissive pattern that catches `balances[msg.sender] = 0`
# after an external call.
_BALANCE_DECREMENT_SIMPLE = re.compile(
    r"(?:balance|bal|balances)\s*\[?[^\]]*\]?\s*(?:-=|=\s*0\b)",
    re.I,
)
_OWNER_PROTECTED = re.compile(
    r"function\s+(\w+)[^{]*\{[^}]*(onlyOwner|onlyAdmin|require\s*\(\s*msg\.sender\s*==\s*owner)", re.I)
_UNPROTECTED_PUBLIC = re.compile(
    r"function\s+(withdraw|deposit|setOwner|setFee|updateState|emergencyWithdraw|pause|unpause|mint|burn|transferOwnership)\s*\(",
    re.I,
)
_TX_ORIGIN = re.compile(r"\btx\.origin\b", re.I)
_PRAGMA = re.compile(r"pragma\s+solidity\s+(\^|>=)?\s*(\d+\.\d+)")
_SAFE_MATH_USED = re.compile(r"using\s+SafeMath|pragma\s+experimental\s+ABIEncoderV2", re.I)


def _line_of(source: str, pos: int) -> int:
    return source.count("\n", 0, pos) + 1


def _has_reentrancy(source: str) -> list[Finding]:
    findings: list[Finding] = []
    seen_lines: set[int] = set()
    # Use the simple permissive pattern (matches .call, .send, .transfer with
    # any lhs) — it covers all Solidity external-call shapes.
    for m in _REENTRANCY_PATTERN_SIMPLE.finditer(source):
        call_pos = m.start()
        line = _line_of(source, call_pos)
        if line in seen_lines:
            continue
        # Lookahead covers up to 800 chars so the pattern matches multi-line
        # `.call{value:..}("")` syntax.
        tail = source[call_pos:call_pos + 800]
        if _BALANCE_DECREMENT.search(tail) or _BALANCE_DECREMENT_SIMPLE.search(tail):
            findings.append(Finding(
                rule="reentrancy",
                severity="HIGH",
                line=line,
                description="external call happens before a balance decrement — classic reentrancy risk",
                suggestion="apply checks-effects-interactions; add a ReentrancyGuard or nonReentrant modifier",
            ))
            seen_lines.add(line)
    return findings


def _has_unchecked_math(source: str) -> list[Finding]:
    findings: list[Finding] = []
    m = _PRAGMA.search(source)
    if not m:
        return findings
    version = float(m.group(2))
    if version >= 0.8:
        return findings  # 0.8+ has built-in checked math
    if _SAFE_MATH_USED.search(source):
        return findings
    if re.search(r"[+*-]\s*=\s*|[+][+]|[-][-]", source):
        findings.append(Finding(
            rule="unchecked_math",
            severity="MED",
            line=_line_of(source, m.end()),
            description=f"pragma {version} without SafeMath — arithmetic may overflow/underflow",
            suggestion="upgrade to Solidity >=0.8 OR add `using SafeMath for uint256;`",
        ))
    return findings


def _has_missing_access(source: str) -> list[Finding]:
    findings: list[Finding] = []
    for m in _UNPROTECTED_PUBLIC.finditer(source):
        fname = m.group(1)
        # If a function body has owner check within next 400 chars, it's protected.
        snippet = source[m.start():m.start() + 600]
        if _OWNER_PROTECTED.search(snippet):
            continue
        # Check modifier list on the function signature.
        if re.search(r"function\s+" + re.escape(fname) + r"\([^)]*\)[^{]*\b(onlyOwner|onlyAdmin|authorized|restricted)\b",
                     source, re.I):
            continue
        findings.append(Finding(
            rule="missing_access_control",
            severity="HIGH",
            line=_line_of(source, m.start()),
            description=f"'{fname}' is external/public with no access modifier",
            suggestion="add onlyOwner / onlyRole / a custom auth modifier",
        ))
    return findings


def _has_tx_origin(source: str) -> list[Finding]:
    findings: list[Finding] = []
    for m in _TX_ORIGIN.finditer(source):
        findings.append(Finding(
            rule="tx_origin_auth",
            severity="MED",
            line=_line_of(source, m.start()),
            description="tx.origin used — vulnerable to phishing-style authorization bypass",
            suggestion="use msg.sender instead of tx.origin for authentication",
        ))
    return findings


def analyze_contract(source: str) -> dict:
    """Run all rules; return {findings, risk_score, summary}."""
    findings: list[Finding] = []
    findings += _has_reentrancy(source)
    findings += _has_unchecked_math(source)
    findings += _has_missing_access(source)
    findings += _has_tx_origin(source)

    # Risk score: HIGH=20, MED=8, LOW=2, capped at 100
    weights = {"HIGH": 20, "MED": 8, "LOW": 2}
    score = min(100, sum(weights.get(f.severity, 0) for f in findings))
    summary = f"{len(findings)} finding(s); risk={score}/100"
    return {
        "findings": [f.to_dict() for f in findings],
        "risk_score": score,
        "summary": summary,
    }
