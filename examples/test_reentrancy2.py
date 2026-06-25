"""Refresh test for Sprint 1.6 — clear pycache, then run."""
import importlib, sys

# Clear the cached bytecode for the analyzer module.
for k in list(sys.modules):
    if "contract_analyzer" in k:
        del sys.modules[k]

from omni.tools.crypto.contract_analyzer import analyze_contract

src = open("data/examples/Vulnerable.sol", encoding="utf-8").read()
r = analyze_contract(src)
for f in r["findings"]:
    print(f["rule"], f["line"], f["severity"], "|", f["description"])
print("risk", r["risk_score"])
