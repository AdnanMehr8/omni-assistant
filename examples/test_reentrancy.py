"""Quick test for Sprint 1.6 — reentrancy detection of `.call{value:..}("")` syntax."""
from omni.tools.crypto.contract_analyzer import analyze_contract


CASES = {
    "modern_syntax": """
pragma solidity ^0.7.6;
contract V {
    mapping(address => uint) public bal;
    function withdraw() public {
        uint amt = bal[msg.sender];
        (bool ok,) = msg.sender.call{value: amt}("");
        bal[msg.sender] = 0;
    }
}
""",
    "classic_syntax": """
pragma solidity ^0.7.6;
contract V {
    mapping(address => uint) public bal;
    function withdraw() public {
        uint amt = bal[msg.sender];
        msg.sender.call(abi.encodeWithSignature("foo()"));
        bal[msg.sender] = 0;
    }
}
""",
    "send_syntax": """
pragma solidity ^0.7.6;
contract V {
    function pay() public {
        payable(msg.sender).send(1 ether);
        balances[msg.sender] = 0;
    }
    mapping(address => uint) public balances;
}
""",
    "transfer_syntax": """
pragma solidity ^0.7.6;
contract V {
    function pay() public {
        payable(msg.sender).transfer(1 ether);
        balances[msg.sender] = 0;
    }
    mapping(address => uint) public balances;
}
""",
    "safe_pattern": """
pragma solidity ^0.7.6;
contract V {
    mapping(address => uint) public bal;
    function withdraw() public {
        uint amt = bal[msg.sender];
        bal[msg.sender] = 0;
        (bool ok,) = msg.sender.call{value: amt}("");
    }
}
""",
}


def rule_hits(report):
    return sorted({f["rule"] for f in report["findings"]})


for name, src in CASES.items():
    r = analyze_contract(src)
    print(f"{name:18s} risk={r['risk_score']:3d}  rules={rule_hits(r)}")
