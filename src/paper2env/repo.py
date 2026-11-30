"""Clone a repository and collect the files that describe how to build it."""
from __future__ import annotations

import fnmatch
import subprocess
from pathlib import Path

# Files most likely to hold build or environment information, in priority order.
KNOWN_FILES = [
    "README*", "INSTALL*", "BUILDING*", "BUILD*", "docs/INSTALL*",
    "Dockerfile*", "docker-compose*.yml", "*.dockerfile",
    "requirements*.txt", "environment*.yml", "setup.py", "setup.cfg", "pyproject.toml",
    "CMakeLists.txt", "Makefile", "configure.ac", "configure", "build.sh", "install.sh",
    "package.json", "Cargo.toml", "go.mod", "pom.xml", "build.gradle",
    ".github/workflows/*.yml", ".github/workflows/*.yaml", ".travis.yml",
]
PER_FILE_CHARS = 6000
TOTAL_CHARS = 30000


class CloneError(RuntimeError):
    pass


def clone(url: str, dest: Path, timeout: int = 300) -> Path:
    dest = Path(dest)
    if (dest / ".git").exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", url, str(dest)],
            capture_output=True, text=True, timeout=timeout,
            env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin"},
        )
    except subprocess.TimeoutExpired as exc:
        raise CloneError(f"git clone timed out after {timeout}s: {url}") from exc
    if proc.returncode != 0:
        raise CloneError(proc.stderr.strip().splitlines()[-1] if proc.stderr else "git clone failed")
    return dest


def _matches(rel: str, pattern: str) -> bool:
    # Case is ignored, because repositories also use names such as readme.md or makefile.
    rel, pattern = rel.lower(), pattern.lower()
    if "/" not in pattern and "/" in rel:
        return False  # a bare name such as "README*" means a file at the top level
    return fnmatch.fnmatchcase(rel, pattern)


def gather_context(repo_dir: Path, per_file: int = PER_FILE_CHARS, total: int = TOTAL_CHARS) -> dict:
    """Return {"tree": [...top-level names...], "files": {relpath: text}}."""
    repo_dir = Path(repo_dir)
    all_files = sorted(
        str(p.relative_to(repo_dir)) for p in repo_dir.rglob("*")
        if p.is_file() and ".git/" not in f"{p}/" and "node_modules" not in p.parts
    )
    chosen: list[str] = []
    for pattern in KNOWN_FILES:
        for rel in all_files:
            if rel not in chosen and _matches(rel, pattern):
                chosen.append(rel)
    files: dict[str, str] = {}
    used = 0
    for rel in chosen:
        if used >= total:
            break
        try:
            text = (repo_dir / rel).read_text(errors="replace")
        except OSError:
            continue
        text = text[: min(per_file, total - used)]
        files[rel] = text
        used += len(text)
    tree = sorted(p.name + ("/" if p.is_dir() else "") for p in repo_dir.iterdir() if p.name != ".git")
    return {"tree": tree, "files": files}
