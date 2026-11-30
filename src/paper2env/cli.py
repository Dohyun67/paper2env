"""Command line: `paper2env extract` finds the repository, `paper2env run` builds and tests it."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import docker_ops, llm as llm_mod, pipeline, pdf, repo


def cmd_extract(args: argparse.Namespace) -> int:
    text = pdf.extract_text(args.pdf)
    cands = pdf.find_repo_candidates(text)
    if not cands:
        print(f"{pipeline.NO_REPO}: no repository URL was found in the PDF")
        return 1
    print(cands[0].url)  # the best candidate; other URLs in the paper are cited related work
    if args.clone:
        dest = Path(args.out) / "repo"
        repo.clone(cands[0].url, dest)
        ctx = repo.gather_context(dest)
        print(f"\ncloned {cands[0].url} -> {dest}")
        print("top-level:", " ".join(ctx["tree"]))
        for rel, body in ctx["files"].items():
            print(f"  {rel} ({len(body)} chars)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    if not docker_ops.docker_available():
        print("error: docker daemon is not reachable", file=sys.stderr)
        return 2
    try:
        llm = llm_mod.make_llm(args.model)
    except llm_mod.LLMError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    res = pipeline.run(args.pdf, Path(args.out), llm, max_iters=args.max_iters, platform=args.platform)
    print(f"{res.status}  repo={res.repo_url}  builds={len(res.iterations)}  {res.seconds}s")
    if res.failure:
        print("failure:", res.failure)
    print(f"report: {Path(args.out) / 'report.json'}")
    return 0 if res.status == pipeline.PASSED else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="paper2env", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("extract", help="print the repository a paper most likely announces (no LLM)")
    p.add_argument("pdf")
    p.add_argument("--clone", action="store_true", help="also clone that repository into OUT/repo")
    p.add_argument("--out", default="workdir")
    p.set_defaults(func=cmd_extract)
    r = sub.add_parser("run", help="paper PDF -> Docker image -> smoke test")
    r.add_argument("pdf")
    r.add_argument("--out", default="workdir")
    r.add_argument("--max-iters", type=int, default=5)
    r.add_argument("--platform", default=None, help="e.g. linux/amd64 (default: host)")
    r.add_argument("--model", default=None)
    r.set_defaults(func=cmd_run)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
