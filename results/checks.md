# Direct checks

`PASSED` is the verdict of the tool itself. For four images I therefore ran commands of my
own, on inputs that the smoke tests had not used. Each command ran in the image that the
`paper2env` run had built, with the same limits as a smoke test:

```
docker run --rm --network none --memory 2g --cpus 2 <image> sh -c '<command>'
```

## E9Patch: instrument `/bin/ls`

```
cd /src && ./e9tool -M "asm=/xor.*/" -P print /bin/ls -o /tmp/ls.p >/dev/null 2>&1; echo "rewrite rc=$?"; /tmp/ls.p / 2>&1 | head -2
```

```
rewrite rc=0
xor %ebp, %ebp
xor %r8d, %r8d
```

The rewritten `ls` runs and prints each `xor` instruction that it executes.

## RedFat: harden `/bin/ls`

```
cd /src && ./redfat /bin/ls -o /tmp/ls.rf >/dev/null 2>&1; echo "harden rc=$?"; LD_PRELOAD=/src/libredfat.so /tmp/ls.rf / 2>&1 | head -2 | tr "\n" " "
```

```
harden rc=0
bin boot
```

## RetroWrite: rewrite a program, reassemble it, and run it

```
mkdir -p /work && cd /work && printf "#include <stdio.h>\nint main(){puts(\"hello from rewritten binary\");return 0;}" > t.c && gcc -fPIE -pie -o t t.c && (cd /src && python3 retrowrite /work/t /work/t.s >/dev/null 2>&1; echo "rewrite rc=$?") && gcc -fPIE -pie -o t2 t.s && ./t2
```

```
rewrite rc=0
hello from rewritten binary
```

## Slither: a second contract, with a reentrancy bug

```
mkdir -p /w && cd /w && printf "pragma solidity 0.8.19;\ncontract B { mapping(address=>uint) bal; function w() public { (bool ok,) = msg.sender.call{value: bal[msg.sender]}(\"\"); require(ok); bal[msg.sender]=0; } }\n" > B.sol && slither B.sol 2>&1 | grep -iE "reentrancy|analyzed" | head -3
```

```
Detector: reentrancy-eth
Reentrancy in B.w() (B.sol#2):
Reference: https://github.com/crytic/slither/wiki/Detector-Documentation#reentrancy-vulnerabilities-1
```

## Image sizes

As printed by `docker images` after the runs.

| Image | Size |
|---|---|
| `paper2env/agentless` | 1.13 GB |
| `paper2env/croaring` | 835 MB |
| `paper2env/e9patch` | 357 MB |
| `paper2env/fast_float` | 432 MB |
| `paper2env/pycg` | 203 MB |
| `paper2env/redfat` | 393 MB |
| `paper2env/repo2run` | 399 MB |
| `paper2env/retrowrite` | 447 MB |
| `paper2env/simdjson` | 574 MB |
| `paper2env/slither` | 352 MB |
