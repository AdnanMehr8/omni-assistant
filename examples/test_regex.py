"""Verify the reentrancy regex matches `.call{value:..}("")`."""
import re

p = re.compile(r'\.\s*(?:call\s*(?:\{[^}]*\})?|send|transfer)\s*\(', re.I)
src = '''
pragma solidity ^0.7.6;
contract V {
    mapping(address => uint) public bal;
    function withdraw() public {
        uint amt = bal[msg.sender];
        (bool ok,) = msg.sender.call{value: amt}("");
        bal[msg.sender] = 0;
    }
}
'''
matches = list(p.finditer(src))
print(f"matches: {len(matches)}")
for m in matches:
    print(f"  at {m.start()}: {src[m.start():m.start()+50]!r}")

# Also test: do we get the second match too (later)? In reentrancy, we want
# ONE finding per offending function. Test with two separate calls:
src2 = '''
contract V {
    function f() public { x.call(""); y = 0; }
    function g() public { a.send(1); b = 0; }
}
'''
m2 = list(p.finditer(src2))
print(f"two-fn matches: {len(m2)}")
