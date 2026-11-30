"""LLM-backed decisions: pick repo, write Dockerfile, repair failures, judge test runs."""
from __future__ import annotations

from .llm import LLM, ask_json
from .pdf import Candidate

SYS_PICK = (
    "You select the official source-code repository of a research paper from candidate URLs. "
    "Reply with JSON: {\"url\": <one candidate url or null>, \"reason\": <short>}. "
    "Prefer the repository released by the paper's authors for the paper's own tool; "
    "ignore repositories that are only cited as related work or baselines."
)

SYS_DOCKERFILE = (
    "You write Dockerfiles that build open-source research software reproducibly. "
    "The Docker build context is the repository root, so `COPY . /src` gives the sources. "
    "Rules: pin a plain Debian/Ubuntu or official language base image; use non-interactive apt; "
    "no GPU, no downloads of private data, no secrets. Use only the information given. "
    "Choose a smoke test: ONE short shell command (under 60 s, no network) that proves the software "
    "works by running its main function on a small real input, e.g. the repo's smallest example or "
    "a tiny input created inside the command. Use `--help` or a version flag only if real work needs "
    "credentials, network access or special hardware, and say so in the notes. "
    "Reply with JSON: {\"dockerfile\": <full text>, \"smoke_test\": <shell command>, "
    "\"expect\": <what a passing run looks like>, \"platform\": <\"linux/amd64\" if the software only "
    "supports x86_64, else the target platform given>, \"notes\": <assumptions and risks>}."
)

SYS_FIX = (
    "You repair a Docker environment for research software. Either the build failed, or the image "
    "built but its smoke test failed; the problem report says which. Diagnose the root cause, then "
    "return the COMPLETE corrected Dockerfile and the smoke test to run next. Change the smoke test "
    "only if the command itself was wrong; never weaken it to hide a real failure. Do not repeat a "
    "change that already failed (see history). "
    "Reply with JSON: {\"diagnosis\": <short>, \"dockerfile\": <full text>, "
    "\"smoke_test\": <shell command>, \"expect\": <what a passing run looks like>}."
)

SYS_JUDGE = (
    "You judge whether a smoke test of a built program passed. Exit code 0 alone is not enough "
    "if the output shows an error, and a non-zero exit can be fine for usage/help output. "
    "Reply with JSON: {\"passed\": true|false, \"reason\": <short>}."
)


def pick_repo(llm: LLM, candidates: list[Candidate], paper_head: str) -> str | None:
    """Return the candidate that is the paper's own repository, or None if there is none."""
    if not candidates:
        return None
    listing = "\n".join(
        f"- {c.url}\n  contexts: " + " | ".join(c.contexts[:2]) for c in candidates
    )
    user = f"Paper beginning:\n{paper_head[:1500]}\n\nCandidates:\n{listing}"
    answer = ask_json(llm, SYS_PICK, user).get("url")
    # Accept only a URL that is really among the candidates.
    known = {c.url.lower(): c.url for c in candidates}
    return known.get(str(answer).lower().rstrip("/")) if answer else None


def _render_ctx(ctx: dict) -> str:
    parts = ["Top-level entries: " + " ".join(ctx["tree"])]
    for rel, body in ctx["files"].items():
        parts.append(f"===== {rel} =====\n{body}")
    return "\n\n".join(parts)


def write_dockerfile(llm: LLM, ctx: dict, platform: str) -> dict:
    user = f"Target platform: {platform}\n\n{_render_ctx(ctx)}"
    out = ask_json(llm, SYS_DOCKERFILE, user, max_tokens=6000)
    if "dockerfile" not in out:
        raise ValueError("model reply has no 'dockerfile' key")
    return out


def fix_environment(llm: LLM, dockerfile: str, test: dict, problem: str,
                    history: list[str], ctx: dict) -> dict:
    """Ask for a corrected Dockerfile (and smoke test) after a failed build or a failed test."""
    hist = "\n".join(f"- {h}" for h in history) or "(none)"
    user = (
        f"Current Dockerfile:\n{dockerfile}\n\n"
        f"Current smoke test: {test['command']}\nExpected: {test['expect']}\n\n"
        f"Problem:\n{problem}\n\n"
        f"Earlier attempts (diagnoses):\n{hist}\n\n{_render_ctx(ctx)[:12000]}"
    )
    out = ask_json(llm, SYS_FIX, user, max_tokens=6000)
    if "dockerfile" not in out:
        raise ValueError("model reply has no 'dockerfile' key")
    return out


def judge_run(llm: LLM, command: str, expect: str, exit_code: int, output: str) -> dict:
    user = (
        f"Command: {command}\nExpected: {expect}\nExit code: {exit_code}\n"
        f"Output (tail):\n{output[-3000:]}"
    )
    return ask_json(llm, SYS_JUDGE, user, max_tokens=500)
