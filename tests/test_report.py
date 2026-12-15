"""Tests for the report structure checker and the committed example."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "repo-doctor" / "scripts" / "check_report.py"
EXAMPLE = ROOT / "examples" / "sample-audit-report.md"

spec = importlib.util.spec_from_file_location("repo_doctor_report", SCRIPT)
checker = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(checker)


def test_example_report_passes() -> None:
    problems = checker.check_report(EXAMPLE.read_text(encoding="utf-8"))
    assert problems == []


def test_example_report_cli() -> None:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(EXAMPLE)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "report ok" in completed.stdout


def test_example_is_labeled_as_fiction() -> None:
    text = EXAMPLE.read_text(encoding="utf-8")
    assert "Example only" in text
    assert "were not executed" in text


def test_incomplete_report_fails(tmp_path: Path) -> None:
    report = tmp_path / "report.md"
    marker = "TO" + "DO"
    report.write_text(f"# Partial\n\n## Findings\n\n{marker}\n", encoding="utf-8")
    problems = checker.check_report(report.read_text(encoding="utf-8"))
    assert any("Mode and authorization" in problem for problem in problems)
    assert any("placeholder" in problem for problem in problems)


def test_passed_without_a_command_fails() -> None:
    text = """# Audit

## Mode and authorization

Mode: `audit-only`. Push to the default branch was not authorized.

## Findings

None.

## Changes

None.

## Validation

### Passed

- tests passed

### Failed

None.

### Not run

None.

## Remaining risks

None.

## Git delivery

This is not a git operation.
"""
    problems = checker.check_report(text)
    assert any("Passed" in problem and "backticks" in problem for problem in problems)
