"""Thin LLM layer: one `complete(system, user)` call, plus JSON parsing of the reply."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Protocol

DEFAULT_MODEL = "claude-sonnet-5-5"


class LLM(Protocol):
    def complete(self, system: str, user: str, max_tokens: int = 4096) -> str: ...


class LLMError(RuntimeError):
    pass


class ClaudeLLM:
    def __init__(self, model: str | None = None):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise LLMError("ANTHROPIC_API_KEY is not set")
        import anthropic

        self._api_error = anthropic.APIError
        self.client = anthropic.Anthropic()
        self.model = model or os.environ.get("PAPER2ENV_MODEL", DEFAULT_MODEL)

    def complete(self, system: str, user: str, max_tokens: int = 4096) -> str:
        try:
            msg = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except self._api_error as exc:  # wrong key, rate limit, network trouble, ...
            raise LLMError(f"the API call failed: {exc}") from exc
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


class ClaudeCodeLLM:
    """The same call through the `claude` command of Claude Code, which uses its own login."""

    def __init__(self, model: str | None = None):
        self.model = model or os.environ.get("PAPER2ENV_MODEL", DEFAULT_MODEL)

    def complete(self, system: str, user: str, max_tokens: int = 4096) -> str:
        # Print mode, our system prompt, no tools and no user settings: a plain question and answer.
        cmd = ["claude", "-p", "--system-prompt", system, "--tools", "",
               "--setting-sources", "", "--model", self.model]
        try:
            proc = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired as exc:
            raise LLMError("the claude command gave no answer within 15 minutes") from exc
        if proc.returncode != 0 or not proc.stdout.strip():
            raise LLMError(f"the claude command failed: {(proc.stderr or proc.stdout).strip()[-300:]}")
        return proc.stdout


def make_llm(model: str | None = None) -> LLM:
    """Use the Anthropic API if a key is set, otherwise Claude Code if it is installed."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return ClaudeLLM(model)
    if shutil.which("claude"):
        return ClaudeCodeLLM(model)
    raise LLMError("no LLM available: set ANTHROPIC_API_KEY, or install Claude Code and log in")


def parse_json(text: str) -> dict:
    """Extract the first JSON object from a model reply (handles ```json fences)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text[text.find("{"): text.rfind("}") + 1]
    try:
        return json.loads(candidate)
    except (json.JSONDecodeError, ValueError) as exc:
        raise LLMError(f"model reply is not valid JSON: {text[:200]!r}") from exc


def ask_json(llm: LLM, system: str, user: str, max_tokens: int = 4096) -> dict:
    try:
        return parse_json(llm.complete(system, user, max_tokens))
    except LLMError:
        retry = user + "\n\nReply with ONE valid JSON object and nothing else."
        return parse_json(llm.complete(system, retry, max_tokens))
