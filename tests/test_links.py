"""Relative links always resolve. External links are checked only when asked."""

from __future__ import annotations

import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SKIP_DIRS = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "node_modules",
}


def _markdown_files() -> list[Path]:
    found: list[Path] = []
    for path in ROOT.rglob("*.md"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        found.append(path)
    return found


def test_relative_markdown_links_resolve() -> None:
    missing: list[str] = []
    for path in _markdown_files():
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            relative = target.split("#", 1)[0]
            if not relative:
                continue
            if not (path.parent / relative).exists():
                missing.append(f"{path.relative_to(ROOT)} -> {target}")
    assert missing == []


def test_external_links_when_enabled() -> None:
    if os.environ.get("CHECK_EXTERNAL_LINKS") != "1":
        return
    failed: list[str] = []
    seen: set[str] = set()
    for path in _markdown_files():
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if not target.startswith(("http://", "https://")) or target in seen:
                continue
            seen.add(target)
            request = urllib.request.Request(
                target,
                method="GET",
                headers={"User-Agent": "repo-doctor-link-check"},
            )
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
            except urllib.error.HTTPError as error:
                status = error.code
            except urllib.error.URLError as error:
                failed.append(f"{target} ({error.reason})")
                continue
            if status >= 400:
                failed.append(f"{target} ({status})")
    assert failed == []
