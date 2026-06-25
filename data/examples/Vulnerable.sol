pragma solidity ^0.7.6;
contract Vulnerable {
    mapping(address => uint) public balances;
    function withdraw() public {
        uint amt = balances[msg.sender];
        (bool ok,) = msg.sender.call{value: amt}("");
        balances[msg.sender] = 0;
    }
    function setOwner(address _) public {}
    function emergencyWithdraw() public {}
    function auth() public { require(tx.origin == owner); }
}
