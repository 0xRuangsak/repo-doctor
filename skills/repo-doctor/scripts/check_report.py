#!/usr/bin/env python3
"""Check that a repo-doctor report has the required evidence sections.

The checker looks at structure only. It cannot tell whether a command was
actually run. Python 3.11+ standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

VERSION = "1.0.0"

H2_REQUIRED = (
    "Mode and authorization",
    "Findings",
    "Changes",
    "Validation",
    "Remaining risks",
    "Git delivery",
)
H3_REQUIRED = ("Passed", "Failed", "Not run")
MODES = ("audit-only", "audit-and-fix", "full-hardening", "agent-harness")
SEVERITY_BULLET = re.compile(r"^- \*\*(critical|high|medium|low)\*\*\s+\S")
BULLET = re.compile(r"^- \S")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
GIT_PHRASES = (
    "not a git operation",
    "local commit",
    "pull request",
    "pushed",
    "blocked",
    "left uncommitted",
)


def check_report(text: str) -> list[str]:
    """Return a list of problems. An empty list means the report is well formed."""
    problems: list[str] = []
    placeholder = "TO" + "DO"
    unfinished = "FILL " + "IN"
    if placeholder in text or unfinished in text:
        problems.append("Report still contains a placeholder marker.")
    headings = [
        (len(match.group(1)), match.group(2), index)
        for index, line in enumerate(text.splitlines())
        if (match := HEADING.match(line))
    ]
    h1 = [item for item in headings if item[0] == 1]
    if len(h1) != 1:
        problems.append("Report must contain exactly one level-1 heading.")
    h2 = {item[1]: item[2] for item in headings if item[0] == 2}
    for name in H2_REQUIRED:
        if name not in h2:
            problems.append(f"Missing section: ## {name}")
    if problems and any(name not in h2 for name in ("Validation", "Mode and authorization")):
        return _unique(problems)

    if "Mode and authorization" in h2:
        body = _section_body(text, h2["Mode and authorization"], 2)
        if not any(mode in body for mode in MODES):
            problems.append(
                "Mode and authorization must name audit-only, audit-and-fix, "
                "full-hardening, or agent-harness."
            )
        if "authoriz" not in body.lower():
            problems.append("Mode and authorization must state what was authorized.")

    section_kinds = {
        "Findings": "severity",
        "Changes": "path",
        "Remaining risks": "prose",
    }
    for name, kind in section_kinds.items():
        if name not in h2:
            continue
        problems.extend(_list_section(name, _section_body(text, h2[name], 2), kind))

    if "Validation" in h2:
        validation = _section_body(text, h2["Validation"], 2)
        h3 = {
            match.group(2): index
            for index, line in enumerate(validation.splitlines())
            if (match := HEADING.match(line)) and len(match.group(1)) == 3
        }
        for name in H3_REQUIRED:
            if name not in h3:
                problems.append(f"Missing section: ### {name}")
                continue
            body = _section_body(validation, h3[name], 3)
            problems.extend(_evidence_section(name, body))

    if "Git delivery" in h2:
        body = _section_body(text, h2["Git delivery"], 2).lower()
        if not body.strip() or body.strip() == "none.":
            problems.append("Git delivery must say what happened to the changes.")
        elif not any(phrase in body for phrase in GIT_PHRASES):
            problems.append(
                "Git delivery must say whether the result was local commits, a pull request, "
                "a push, blocked, left uncommitted, or not a git operation."
            )
    return _unique(problems)


def _list_section(name: str, body: str, kind: str) -> list[str]:
    problems: list[str] = []
    bullets = [line for line in body.splitlines() if BULLET.match(line)]
    if body.strip() == "None.":
        return problems
    if not bullets:
        problems.append(f"{name} must be 'None.' or a list of bullets.")
        return problems
    if kind == "severity":
        for line in bullets:
            if not SEVERITY_BULLET.match(line):
                problems.append(
                    f"{name} bullets must start with **critical**, **high**, "
                    "**medium**, or **low**."
                )
                break
    elif kind == "path" and any("`" not in line for line in bullets):
        problems.append(f"{name} bullets must name a path in backticks.")
    return problems


def _evidence_section(name: str, body: str) -> list[str]:
    if body.strip() == "None.":
        return []
    bullets = [line for line in body.splitlines() if BULLET.match(line)]
    if not bullets:
        return [f"Validation / {name} must be 'None.' or a list of bullets."]
    problems: list[str] = []
    if any("`" not in line for line in bullets):
        problems.append(f"Validation / {name} bullets must include the command in backticks.")
    return problems


def _section_body(text: str, heading_index: int, level: int) -> str:
    lines = text.splitlines()
    body: list[str] = []
    for line in lines[heading_index + 1 :]:
        match = HEADING.match(line)
        if match and len(match.group(1)) <= level:
            break
        body.append(line)
    return "\n".join(body).strip()


def _unique(problems: list[str]) -> list[str]:
    seen: list[str] = []
    for problem in problems:
        if problem not in seen:
            seen.append(problem)
    return seen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a repo-doctor report's structure.")
    parser.add_argument("report", nargs="?", help="Path to the markdown report.")
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0
    if not args.report:
        print("Usage: check_report.py <report.md>", file=sys.stderr)
        return 2
    path = Path(args.report)
    if not path.is_file():
        print(f"Not a file: {path}", file=sys.stderr)
        return 2
    problems = check_report(path.read_text(encoding="utf-8"))
    if problems:
        for problem in problems:
            print(problem)
        return 1
    print("report ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
