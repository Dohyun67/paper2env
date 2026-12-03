# Results

This file summarises one run of `paper2env` on the ten sample papers, and a comparison in
which the same model was asked only once, as one would ask a chatbot.

## Summary

| Paper | Chatbot, asked once | paper2env, first attempt | paper2env, final | Builds | Time | Image size |
|---|---|---|---|---|---|---|
| E9Patch | `BUILD FAILED` | `PASSED` | `PASSED` | 1 | 100 s | 357 MB |
| RedFat | `BUILD FAILED` | `TEST FAILED` | `PASSED` | 2 | 157 s | 393 MB |
| RetroWrite | `PASSED` | `PASSED` | `PASSED` | 1 | 142 s | 447 MB |
| PyCG | `TEST FAILED` | `TEST FAILED` | `PASSED` | 2 | 77 s | 203 MB |
| Slither | `PASSED` | `PASSED` | `PASSED` | 1 | 135 s | 352 MB |
| Agentless | `PASSED` | `PASSED` | `PASSED` | 1 | 221 s | 1.13 GB |
| Repo2Run | `PASSED` | `PASSED` | `PASSED` | 1 | 130 s | 399 MB |
| simdjson | `PASSED` | `PASSED` | `PASSED` | 1 | 160 s | 574 MB |
| fast_float | `PASSED` | `PASSED` | `PASSED` | 1 | 93 s | 432 MB |
| CRoaring | `PASSED` | `TEST FAILED` | `PASSED` | 2 | 163 s | 835 MB |
| **Passed** | 7 of 10 | 7 of 10 | 10 of 10 | | | |

*Builds*, *Time* and *Image size* belong to the `paper2env` run. The times were measured while
several runs shared the machine, and the sizes are those printed by `docker images`. The table
reports one run per paper. Because the LLM's answers vary, another run can need a different
number of builds.

A run on Scalpel, a paper that is not among the samples, ended with `PASSED` after two builds
and 202 s. Here the repair step corrected the Dockerfile and not the test: the first image
lacked the runtime dependencies, because the repository's `pyproject.toml` declares none.

## How the runs were made

- Model: `claude-sonnet-5-5`, called through Claude Code.
- Machine: an x86-64 Linux server with Docker 28.
- `paper2env`: the default options.
- Comparison: the model received the full text of the paper and the request below, once. It
  saw no repository files and got no build output back. Its Dockerfile was then built from an
  empty directory, and its command was run and judged in the same way as a smoke test of
  `paper2env`. The script of the comparison is
  [`scripts/chatbot_once.py`](scripts/chatbot_once.py). To repeat it for one paper, run
  `python scripts/chatbot_once.py papers/pycg.pdf runs/chatbot_pycg` after the installation.

```
Below is the text of a research paper. I want to try the software that this paper
presents. Write a Dockerfile that builds it, and give me one short shell command I can
run inside the image to check that the build works. The Dockerfile must be
self-contained: I will build it from an empty directory.
Reply with JSON: {"dockerfile": <full text>, "smoke_test": <shell command>,
"expect": <what a passing run looks like>}.
```

## Direct checks

`PASSED` is the verdict of the tool itself. For four images I therefore ran commands of my
own, on inputs that the smoke tests had not used. Each command ran in the image that the
`paper2env` run had built, with the same limits as a smoke test:

```
docker run --rm --network none --memory 2g --cpus 2 <image> sh -c '<command>'
```

### E9Patch: instrument `/bin/ls`

```
cd /src && ./e9tool -M "asm=/xor.*/" -P print /bin/ls -o /tmp/ls.p >/dev/null 2>&1; echo "rewrite rc=$?"; /tmp/ls.p / 2>&1 | head -2
```

```
rewrite rc=0
xor %ebp, %ebp
xor %r8d, %r8d
```

The rewritten `ls` runs and prints each `xor` instruction that it executes.

### RedFat: harden `/bin/ls`

```
cd /src && ./redfat /bin/ls -o /tmp/ls.rf >/dev/null 2>&1; echo "harden rc=$?"; LD_PRELOAD=/src/libredfat.so /tmp/ls.rf / 2>&1 | head -2 | tr "\n" " "
```

```
harden rc=0
bin boot
```

### RetroWrite: rewrite a program, reassemble it, and run it

```
mkdir -p /work && cd /work && printf "#include <stdio.h>\nint main(){puts(\"hello from rewritten binary\");return 0;}" > t.c && gcc -fPIE -pie -o t t.c && (cd /src && python3 retrowrite /work/t /work/t.s >/dev/null 2>&1; echo "rewrite rc=$?") && gcc -fPIE -pie -o t2 t.s && ./t2
```

```
rewrite rc=0
hello from rewritten binary
```

### Slither: a second contract, with a reentrancy bug

```
mkdir -p /w && cd /w && printf "pragma solidity 0.8.19;\ncontract B { mapping(address=>uint) bal; function w() public { (bool ok,) = msg.sender.call{value: bal[msg.sender]}(\"\"); require(ok); bal[msg.sender]=0; } }\n" > B.sol && slither B.sol 2>&1 | grep -iE "reentrancy|analyzed" | head -3
```

```
Detector: reentrancy-eth
Reentrancy in B.w() (B.sol#2):
Reference: https://github.com/crytic/slither/wiki/Detector-Documentation#reentrancy-vulnerabilities-1
```
