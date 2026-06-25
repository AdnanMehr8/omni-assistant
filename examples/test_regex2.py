import re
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
p_call = re.compile(r'\.\s*(?:call\s*(?:\{[^}]*\})?|send|transfer)\s*\(', re.I)
m = p_call.search(src)
print('call match at', m.start() if m else None)
tail = src[m.start():m.start()+800]
print('tail:', repr(tail[:120]))
p_bal = re.compile(r'balance\s*[a-z]*\s*[-]=|balances\s*\[[^\]]+\]\s*[-]=', re.I)
b = p_bal.search(tail)
print('balance match at offset', b.start() if b else None)
