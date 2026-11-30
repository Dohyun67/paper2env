"""Docker build/run with resource limits. Untrusted code: no host mounts, no secrets."""
from __future__ import annotations

import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DockerResult:
    ok: bool
    exit_code: int
    output: str
    timed_out: bool = False


def tail(text: str, lines: int = 80) -> str:
    return "\n".join(text.splitlines()[-lines:])


def docker_available() -> bool:
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def host_platform() -> str:
    import platform

    return {"x86_64": "linux/amd64", "aarch64": "linux/arm64", "arm64": "linux/arm64"}.get(
        platform.machine(), f"linux/{platform.machine()}"
    )


def image_id(tag: str) -> str:
    """Return the ID of the image that currently has this tag, or "" if there is none."""
    p = subprocess.run(["docker", "images", "-q", tag], capture_output=True, text=True)
    return p.stdout.strip()


def remove_image(ref: str) -> None:
    subprocess.run(["docker", "rmi", ref], capture_output=True)


def build(tag: str, dockerfile: Path, context: Path, platform: str, timeout: int = 1800) -> DockerResult:
    cmd = [
        "docker", "build", "--platform", platform,
        "--force-rm",  # do not leave a stopped container behind when a build step fails
        "-t", tag, "-f", str(dockerfile), str(context),
    ]
    try:
        # errors="replace": program output is not always valid UTF-8 (a test may print binary).
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"").decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return DockerResult(False, -1, out, timed_out=True)
    return DockerResult(p.returncode == 0, p.returncode, p.stdout + p.stderr)


def run(tag: str, command: str, platform: str, timeout: int = 120,
        memory: str = "2g", cpus: str = "2") -> DockerResult:
    name = f"p2e-{uuid.uuid4().hex[:8]}"
    cmd = [
        "docker", "run", "--rm", "--name", name, "--platform", platform,
        "--network", "none", "--memory", memory, "--cpus", cpus, "--pids-limit", "512",
        "--security-opt", "no-new-privileges", tag, "sh", "-c", command,
    ]
    try:
        # errors="replace": program output is not always valid UTF-8 (a test may print binary).
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return DockerResult(False, -1, "", timed_out=True)
    return DockerResult(p.returncode == 0, p.returncode, p.stdout + p.stderr)
