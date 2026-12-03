FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir slither-analyzer solc-select

# Slither needs a Solidity compiler to produce the AST
RUN solc-select install 0.8.19 && solc-select use 0.8.19

# Sample contract with a classic reentrancy bug (like Fig. 5 in the paper)
RUN mkdir -p /work && printf '%s\n' \
  '// SPDX-License-Identifier: MIT' \
  'pragma solidity ^0.8.19;' \
  'contract Vuln {' \
  '  mapping(address => uint) public balances;' \
  '  function deposit() public payable { balances[msg.sender] += msg.value; }' \
  '  function withdraw() public {' \
  '    (bool ok,) = msg.sender.call{value: balances[msg.sender]}("");' \
  '    require(ok);' \
  '    balances[msg.sender] = 0;' \
  '  }' \
  '}' > /work/Vuln.sol

WORKDIR /work
CMD ["slither", "--help"]
