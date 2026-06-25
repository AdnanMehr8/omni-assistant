"""Wallet + smart-contract audit checklist (read-only reference).

Generates a printable checklist for manual audits. Not executable logic —
intentionally a structured list of items to verify.
"""
from __future__ import annotations


WALLET_CHECKLIST = [
    "Seed phrase generated offline on a hardware device (Ledger / Trezor / Coldcard)",
    "Seed phrase never typed on an internet-connected machine",
    "Passphrase (25th word) enabled for plausible-deniable wallets",
    "Wallet firmware up to date (signed firmware from vendor)",
    "Receiving address verified on device screen before signing",
    "Distinct wallet for long-term cold storage vs daily hot wallet",
    "Multisig (2-of-3 or 3-of-5) for any balance > $10k",
    "Transaction simulation enabled (e.g. Tenderly, Blowfish, Pocket Universe)",
    "Allowance revocations reviewed monthly (revoke.cash / Etherscan)",
    "Phishing protection: bookmarks for dapps; never click email/DM links",
]

CONTRACT_CHECKLIST = [
    "Source code verified on Etherscan / block explorer (matches deployed bytecode)",
    "Reentrancy: external calls after state updates (checks-effects-interactions)",
    "Arithmetic: Solidity >=0.8 OR SafeMath on every operation",
    "Access control: every state-changing function has onlyOwner / onlyRole",
    "No tx.origin in authorization checks",
    "Oracle manipulation: TWAP or multi-source; never single-pool spot price",
    "Flash-loan attack surface: pause / delay-sensitive operations",
    "Upgradeability: UUPS / Transparent proxy, storage gap, init reentrancy guard",
    "Signature replay: EIP-712 + chainId; nonce-based when applicable",
    "Emergency pause (Pausable) + multisig-controlled unpause",
    "Event emission for every state change (indexed params for searchability)",
    "Slither / Mythril / Certora formal verification clean (or reviewed caveats)",
    "Bug-bounty program live (Immunefi / Code4rena / Sherlock)",
    "Time-lock for governance / parameter changes (>= 48h)",
    "Owner key held by multisig + timelock, not a single EOA",
]


def render() -> str:
    lines = ["# Wallet Audit Checklist", ""]
    for i, item in enumerate(WALLET_CHECKLIST, 1):
        lines.append(f"- [ ] {i}. {item}")
    lines += ["", "# Smart Contract Audit Checklist", ""]
    for i, item in enumerate(CONTRACT_CHECKLIST, 1):
        lines.append(f"- [ ] {i}. {item}")
    return "\n".join(lines)
