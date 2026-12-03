"""The comparison in RESULTS.md: ask the model once, as one would ask a chatbot.

The model receives only the text of the paper. It sees no repository files, gets no build
output back, and has no second turn. Its Dockerfile is built once from an empty directory,
and its command is run and judged in the same way as a smoke test of paper2env.

usage: python scripts/chatbot_once.py <paper.pdf> <output directory>
"""
import json
import sys
import tempfile
import time
from pathlib import Path

from paper2env import docker_ops, infer, pdf
from paper2env.llm import ask_json, make_llm

SYSTEM = "You are a helpful assistant."
ASK = (
    "Below is the text of a research paper. I want to try the software that this paper "
    "presents. Write a Dockerfile that builds it, and give me one short shell command I can "
    "run inside the image to check that the build works. The Dockerfile must be "
    "self-contained: I will build it from an empty directory.\n"
    "Reply with JSON: {\"dockerfile\": <full text>, \"smoke_test\": <shell command>, "
    "\"expect\": <what a passing run looks like>}.\n\n===== PAPER =====\n"
)


def main() -> int:
    pdf_path, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    name = Path(pdf_path).stem
    t0 = time.time()
    llm = make_llm()
    res = {"paper": pdf_path, "status": "BUILD FAILED"}
    plan = ask_json(llm, SYSTEM, ASK + pdf.extract_text(pdf_path), max_tokens=6000)
    dockerfile = out / "Dockerfile"
    dockerfile.write_text(plan.get("dockerfile", ""))
    res["smoke_test"] = {"command": plan.get("smoke_test", ""), "expect": plan.get("expect", "")}
    tag = f"chatbot/{name}:latest"
    platform = docker_ops.host_platform()
    with tempfile.TemporaryDirectory(dir=out) as ctx:  # the empty build directory
        b = docker_ops.build(tag, dockerfile, Path(ctx), platform, 1800)
    (out / "build_1.log").write_text(b.output)
    res["build"] = {"ok": b.ok, "timed_out": b.timed_out, "log_tail": docker_ops.tail(b.output)[-1500:]}
    if b.ok:
        res["status"] = "TEST FAILED"
        cmd = res["smoke_test"]["command"]
        if cmd:
            r = docker_ops.run(tag, cmd, platform, 120)
            verdict = infer.judge_run(llm, cmd, res["smoke_test"]["expect"], r.exit_code, r.output)
            res["smoke_test"].update(exit_code=r.exit_code, timed_out=r.timed_out,
                                     output_tail=r.output[-1500:], verdict=verdict)
            if verdict.get("passed"):
                res["status"] = "PASSED"
    res["seconds"] = round(time.time() - t0, 1)
    (out / "report.json").write_text(json.dumps(res, indent=2))
    print(f"{res['status']}  {name}  {res['seconds']}s")
    return 0 if res["status"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
