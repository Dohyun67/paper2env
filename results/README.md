# Results

This directory holds the results of one run of `paper2env` on the ten sample papers, and of
the comparison in which the same model was asked only once.

| Paper | Chatbot, asked once | paper2env, first attempt | paper2env, final | Builds | Time |
|---|---|---|---|---|---|
| E9Patch | `BUILD FAILED` | `PASSED` | `PASSED` | 1 | 100 s |
| RedFat | `BUILD FAILED` | `TEST FAILED` | `PASSED` | 2 | 157 s |
| RetroWrite | `PASSED` | `PASSED` | `PASSED` | 1 | 142 s |
| PyCG | `TEST FAILED` | `TEST FAILED` | `PASSED` | 2 | 77 s |
| Slither | `PASSED` | `PASSED` | `PASSED` | 1 | 135 s |
| Agentless | `PASSED` | `PASSED` | `PASSED` | 1 | 221 s |
| Repo2Run | `PASSED` | `PASSED` | `PASSED` | 1 | 130 s |
| simdjson | `PASSED` | `PASSED` | `PASSED` | 1 | 160 s |
| fast_float | `PASSED` | `PASSED` | `PASSED` | 1 | 93 s |
| CRoaring | `PASSED` | `TEST FAILED` | `PASSED` | 2 | 163 s |
| **Passed** | 7 of 10 | 7 of 10 | 10 of 10 | | |

*Builds* and *Time* belong to the `paper2env` run, and the times were measured while several
runs shared the machine. The table reports one run per paper. Because the LLM's answers vary,
another run can need a different number of builds.

## Files

| Directory | Content |
|---|---|
| `paper2env/<paper>/` | The `report.json` and the final `Dockerfile` of the `paper2env` run. |
| `chatbot/<paper>/` | The `report.json` and the `Dockerfile` of the comparison. |
| `scalpel/` | A run on Scalpel, a paper that is not among the samples. Here the repair step corrected the Dockerfile and not the test. |
| `checks.md` | Four images checked directly with commands of my own, and the sizes of the images. |
| `chatbot_once.py` | The script of the comparison. |

In a `report.json` of `paper2env`, `iterations` has one entry per build, and `test_passed`
shows whether the smoke test passed after that build. `smoke_test` holds the final command,
the end of its output, and the verdict of the LLM.

To keep the directory small, the build logs and the cloned repositories are left out. The
`paper` field of each report was set to the path of the PDF in this repository. Nothing else
was changed.

## How the runs were made

- Model: `claude-sonnet-5-5`, called through Claude Code.
- Machine: an x86-64 Linux server with Docker 28.
- `paper2env`: the default options. A small script started the runs together.
- Comparison: the model received the full text of the paper and the request below, once.
  Its Dockerfile was then built, and its command was run and judged in the same way as a
  smoke test of `paper2env`.
  To repeat it for one paper, run
  `python results/chatbot_once.py papers/pycg.pdf runs/chatbot_pycg` after the installation.

```
Below is the text of a research paper. I want to try the software that this paper
presents. Write a Dockerfile that builds it, and give me one short shell command I can
run inside the image to check that the build works. The Dockerfile must be
self-contained: I will build it from an empty directory.
Reply with JSON: {"dockerfile": <full text>, "smoke_test": <shell command>,
"expect": <what a passing run looks like>}.
```
