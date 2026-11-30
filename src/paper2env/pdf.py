"""PDF text extraction and repository URL candidate discovery (no LLM)."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

HOSTS = ("github.com", "gitlab.com")
_URL_RE = re.compile(
    r"https?://(?:www\.)?(" + "|".join(re.escape(h) for h in HOSTS) + r")/([\w.\-]+)/([\w.\-]+)",
    re.IGNORECASE,
)
_REFS_RE = re.compile(r"^\s*(references|bibliography)\s*$", re.IGNORECASE | re.MULTILINE)
# Words that announce a release when they lead up to a URL ("... is available at <URL>").
_HINT_RE = re.compile(
    r"open[- ]*source|source code|available|found at|artifact|release|repository|implementation",
    re.IGNORECASE,
)
LEAD_CHARS = 150
# A link to one file, issue, pull request or commit inside a repository. Papers use these to
# point at other people's code, so such a link does not announce a release.
_DEEP_RE = re.compile(r"/(blob|issues|pull|commits?|raw|compare)/", re.IGNORECASE)


@dataclass
class Candidate:
    url: str
    count: int = 0
    contexts: list[str] = field(default_factory=list)
    score: int = 0


def extract_text(pdf_path: str | Path) -> str:
    reader = PdfReader(str(pdf_path))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    # PDFs often typeset "fi" or "fl" as one ligature character, which breaks URLs such as
    # github.com/aflnet. NFKC turns such characters back into plain letters.
    return unicodedata.normalize("NFKC", text)


def _join_wrapped_urls(text: str) -> str:
    # A URL broken across lines usually ends the first line with "/" or "-".
    return re.sub(r"(https?://\S*[/\-])\n(?=\S)", r"\1", text)


def _clean_repo(name: str) -> str:
    name = name.rstrip(".,;:)]}>\"'")
    if name.endswith(".git"):
        name = name[:-4]
    return name


def _refs_start(text: str) -> int:
    matches = list(_REFS_RE.finditer(text))
    return matches[-1].start() if matches else len(text)


def find_repo_candidates(text: str, context_chars: int = 200) -> list[Candidate]:
    """Return repository URL candidates, best first.

    Score per repository:
      +3  the paper body links to the repository itself (not to a file or issue inside it)
      +2  for each such link that is introduced by a release phrase, e.g. "available at"
      +1  per mention, up to 3
    """
    text = _join_wrapped_urls(text)
    refs_at = _refs_start(text)
    found: dict[str, Candidate] = {}
    announced: set[str] = set()  # repositories that the body links to as a whole
    for m in _URL_RE.finditer(text):
        host, owner, repo = m.group(1).lower(), m.group(2), _clean_repo(m.group(3))
        if not repo:
            continue
        key = f"{host}/{owner}/{repo}".lower()
        cand = found.setdefault(key, Candidate(url=f"https://{host}/{owner}/{repo}"))
        cand.count += 1
        before = m.start() < refs_at
        start, end = max(0, m.start() - context_chars), min(len(text), m.end() + context_chars)
        snippet = " ".join(text[start:end].split())
        cand.contexts.append(snippet)
        if before and not _DEEP_RE.match(text, m.end()):
            announced.add(key)
            lead = " ".join(text[max(0, m.start() - LEAD_CHARS):m.start()].split())
            if _HINT_RE.search(lead):
                cand.score += 2
    for key, cand in found.items():
        cand.score += (3 if key in announced else 0) + min(cand.count, 3)
    # The sort is stable, so on equal scores the URL that appears first in the paper wins.
    return sorted(found.values(), key=lambda c: -c.score)
