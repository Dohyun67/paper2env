"""Orchestrates: PDF -> repo -> Dockerfile -> build, test and repair loop."""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import docker_ops, infer, pdf, repo
from .llm import LLM, LLMError

# How a run can end. The status moves down this list as the run gets further.
NO_REPO = "NO REPO"            # no repository of the paper's own in the PDF, or the clone failed
BUILD_FAILED = "BUILD FAILED"  # the image did not build, even after the repairs
TEST_FAILED = "TEST FAILED"    # the image built, but the smoke test still failed
PASSED = "PASSED"              # the image built and the smoke test passed


@dataclass
class Result:
    paper: str
    status: str = NO_REPO
    repo_url: str | None = None
    platform: str = ""
    iterations: list[dict] = field(default_factory=list)
    smoke_test: dict = field(default_factory=dict)
    failure: str = ""
    seconds: float = 0.0


def run(pdf_path: str, out: Path, llm: LLM, max_iters: int = 5, platform: str | None = None,
        build_timeout: int = 1800, test_timeout: int = 120) -> Result:
    t0 = time.time()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = Result(paper=str(pdf_path), platform=platform or docker_ops.host_platform())
    try:
        res.failure = _work(res, pdf_path, out, llm, max_iters, platform is not None,
                            build_timeout, test_timeout)
    except (LLMError, ValueError) as exc:
        # A failed API call or a reply that cannot be parsed must still end in a report.
        res.failure = f"LLM step failed: {exc}"
    res.seconds = round(time.time() - t0, 1)
    (out / "report.json").write_text(json.dumps(asdict(res), indent=2))
    return res


def _work(res: Result, pdf_path: str, out: Path, llm: LLM, max_iters: int, platform_forced: bool,
          build_timeout: int, test_timeout: int) -> str:
    """Run the steps, record progress in `res`, and return the failure reason ("" if none)."""
    text = pdf.extract_text(pdf_path)
    url = infer.pick_repo(llm, pdf.find_repo_candidates(text), text)
    if not url:
        return "no repository of the paper's own was found in the PDF"
    res.repo_url = url

    try:
        repo_dir = repo.clone(url, out / "repo")
    except repo.CloneError as exc:
        return f"clone failed: {exc}"
    # The clone is the Docker build context. A .dockerignore shipped by the repository would
    # silently keep files out of `COPY . /src`, so remove it from our copy.
    (repo_dir / ".dockerignore").unlink(missing_ok=True)
    ctx = repo.gather_context(repo_dir)
    res.status = BUILD_FAILED

    plan = infer.write_dockerfile(llm, ctx, res.platform)
    if not platform_forced and plan.get("platform") in ("linux/amd64", "linux/arm64"):
        res.platform = plan["platform"]
    dockerfile_text = plan["dockerfile"]
    test = {"command": plan.get("smoke_test", ""), "expect": plan.get("expect", "")}
    res.smoke_test = dict(test)
    dockerfile = out / "Dockerfile"
    tag = f"paper2env/{url.rstrip('/').rsplit('/', 1)[-1].lower()}:latest"
    history: list[str] = []

    # Each attempt builds the image and, if that works, runs the smoke test. A failure of
    # either kind goes back to the LLM, which returns a corrected Dockerfile and test.
    for i in range(1, max_iters + 1):
        dockerfile.write_text(dockerfile_text)
        previous = docker_ops.image_id(tag)
        b = docker_ops.build(tag, dockerfile, repo_dir, res.platform, build_timeout)
        if b.ok and previous and previous != docker_ops.image_id(tag):
            docker_ops.remove_image(previous)  # the tag moved on; do not leave the old image behind
        (out / f"build_{i}.log").write_text(b.output)
        log_tail = docker_ops.tail(b.output)
        attempt = {"iter": i, "ok": b.ok, "timed_out": b.timed_out, "log_tail": log_tail[-1500:]}
        res.iterations.append(attempt)

        if not b.ok:
            res.status = BUILD_FAILED
            failure = f"build failed after {i} attempt(s)"
            problem = f"The Docker build failed. Build log tail:\n{log_tail}"
        else:
            res.status = TEST_FAILED
            if not test["command"]:
                return "no smoke test command proposed"
            r = docker_ops.run(tag, test["command"], res.platform, test_timeout)
            verdict = infer.judge_run(llm, test["command"], test["expect"], r.exit_code, r.output)
            res.smoke_test = dict(test, exit_code=r.exit_code, timed_out=r.timed_out,
                                  output_tail=r.output[-1500:], verdict=verdict)
            attempt["test_passed"] = bool(verdict.get("passed"))
            if verdict.get("passed"):
                res.status = PASSED
                return ""
            failure = f"smoke test failed: {verdict.get('reason', '')}"
            problem = (
                "The image built, but the smoke test failed.\n"
                f"Exit code: {r.exit_code}\nTimed out: {r.timed_out}\n"
                f"Output tail:\n{r.output[-3000:]}\nJudge: {verdict.get('reason', '')}"
            )

        if i == max_iters:
            return failure
        fix = infer.fix_environment(llm, dockerfile_text, test, problem, history, ctx)
        history.append(fix.get("diagnosis", ""))
        attempt["diagnosis"] = history[-1]
        new_test = {"command": fix.get("smoke_test") or test["command"],
                    "expect": fix.get("expect") or test["expect"]}
        if fix["dockerfile"].strip() == dockerfile_text.strip() and new_test == test:
            return failure + " (the model proposed no change)"
        dockerfile_text, test = fix["dockerfile"], new_test
    return failure
