"""Tests for the discovery script against isolated fixture repositories."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "repo-doctor" / "scripts" / "discover.py"
FIXTURES = ROOT / "tests" / "fixtures"

spec = importlib.util.spec_from_file_location("repo_doctor_discover", SCRIPT)
discover = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(discover)


def copy_fixture(name: str, tmp_path: Path) -> Path:
    destination = tmp_path / name
    shutil.copytree(FIXTURES / name, destination)
    return destination


def signal_ids(document: dict) -> set[str]:
    return {item["id"] for item in document["signals"]}


def test_version_flag() -> None:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--version"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert completed.stdout.strip() == "1.0.0"


def test_missing_directory_exits_2(tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path / "missing")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 2


def test_healthy_fixture_has_no_signals(tmp_path: Path) -> None:
    repo = copy_fixture("healthy", tmp_path)
    document = discover.inventory(repo)
    assert document["signals"] == []
    assert "python" in document["languages"]
    assert "python -m pytest" in document["commands"]["test"]
    assert document["ci"][0]["kind"] == "github-actions"
    assert document["docs"]["readme"] == "README.md"
    assert document["docs"]["license"] == "LICENSE"


def test_ai_generated_app_signals(tmp_path: Path) -> None:
    repo = copy_fixture("ai-generated-app", tmp_path)
    document = discover.inventory(repo)
    found = signal_ids(document)
    assert {
        "missing-lockfile",
        "missing-license",
        "missing-ci",
        "missing-tests",
        "readme-command-mismatch",
        "placeholder-auth",
        "placeholder-marker",
    } <= found
    assert "secret-shape" not in found
    mismatches = [
        item["detail"]
        for item in document["signals"]
        if item["id"] == "readme-command-mismatch"
    ]
    assert any("npm start" in detail for detail in mismatches)
    assert any("npm test" in detail for detail in mismatches)


def test_no_iac_fixture(tmp_path: Path) -> None:
    repo = copy_fixture("no-iac", tmp_path)
    document = discover.inventory(repo)
    found = signal_ids(document)
    assert "unmanaged-infrastructure-language" in found
    assert document["iac"] == []
    assert "scripts/provision.sh" in document["notable_scripts"]
    assert "missing-tests" not in found
    assert "missing-ci" not in found
    assert "missing-license" not in found


def test_weak_cicd_and_secret_redaction(tmp_path: Path) -> None:
    repo = copy_fixture("weak-cicd-security", tmp_path)
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(repo)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "fixture-token-not-real" not in completed.stdout
    document = json.loads(completed.stdout)
    found = signal_ids(document)
    assert {
        "pull-request-target",
        "excessive-workflow-permissions",
        "unpinned-github-action",
        "workflow-continue-on-error",
        "dockerfile-floating-tag",
        "env-file-present",
        "missing-lockfile",
    } <= found
    assert all(item["confidence"] == "heuristic" for item in document["signals"])


def test_poor_docs_commands(tmp_path: Path) -> None:
    repo = copy_fixture("poor-docs", tmp_path)
    document = discover.inventory(repo)
    details = " ".join(
        item["detail"]
        for item in document["signals"]
        if item["id"] == "readme-command-mismatch"
    )
    assert "poetry install" in details
    assert "flask" in details
    assert "python -m pytest" in document["commands"]["test"]
    assert "missing-tests" not in signal_ids(document)


def test_poor_agent_harness(tmp_path: Path) -> None:
    repo = copy_fixture("poor-agent-harness", tmp_path)
    document = discover.inventory(repo)
    found = signal_ids(document)
    assert "multiple-agent-instruction-files" in found
    assert "mcp-overbroad-filesystem" in found
    assert "unsafe-agent-instruction" in found
    unsafe_paths = {
        item["path"]
        for item in document["signals"]
        if item["id"] == "unsafe-agent-instruction"
    }
    assert "AGENTS.md" in unsafe_paths
    assert ".cursorrules" in unsafe_paths
    assert ".cursor/rules/skip-tests.mdc" in unsafe_paths
    assert "CLAUDE.md" not in unsafe_paths
    assert ".claude/settings.json" in document["agent_harness"]["hooks"]
    assert ".mcp.json" in document["agent_harness"]["mcp"]
    assert "missing-tests" not in found


def test_tracked_env_file_is_high_and_redacted(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    token = "fixture-token-not-real"
    (repo / ".env").write_text(f"API_TOKEN={token}\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", ".env"], cwd=repo, check=True, capture_output=True)
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(repo), "--format", "text"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert token not in completed.stdout
    document = discover.inventory(repo)
    tracked = [item for item in document["signals"] if item["id"] == "env-file-tracked"]
    assert len(tracked) == 1
    assert tracked[0]["severity"] == "high"
    assert token not in tracked[0]["detail"]


def test_ignored_env_file_is_not_signaled(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".gitignore").write_text(".env\n", encoding="utf-8")
    (repo / ".env").write_text("API_TOKEN=fixture-token-not-real\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    document = discover.inventory(repo)
    assert not any(item["id"].startswith("env-file") for item in document["signals"])


def test_secret_shape_is_redacted(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    key = "AKIA" + ("0EXAMPLE" * 2)
    header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    (repo / "config.py").write_text(f'KEY = "{key}"\nHEADER = "{header}"\n', encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(repo)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert key not in completed.stdout
    assert header not in completed.stdout
    document = json.loads(completed.stdout)
    patterns = {item["detail"] for item in document["signals"] if item["id"] == "secret-shape"}
    assert any("aws-access-key-id" in detail for detail in patterns)
    assert any("private-key" in detail for detail in patterns)


def test_symlink_outside_the_repo_is_not_read(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "notes.txt").symlink_to("/etc/passwd")
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), str(repo)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "root:x:" not in completed.stdout


def test_invalid_skill_frontmatter(tmp_path: Path) -> None:
    skill = tmp_path / "Broken Skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: Broken Skill\ndescription:\n---\n\n# Broken\n",
        encoding="utf-8",
    )
    document = discover.inventory(tmp_path)
    invalid = [item for item in document["signals"] if item["id"] == "invalid-skill-frontmatter"]
    assert invalid
    assert invalid[0]["path"] == "Broken Skill/SKILL.md"


def test_exclude_skips_a_tree(tmp_path: Path) -> None:
    repo = copy_fixture("ai-generated-app", tmp_path)
    document = discover.inventory(repo, excludes=["src"])
    assert "placeholder-auth" not in signal_ids(document)


def test_this_repository_has_no_heuristic_signals_outside_fixtures() -> None:
    document = discover.inventory(ROOT, excludes=["tests/fixtures"])
    assert document["signals"] == [], document["signals"]


def test_skill_directory_does_not_flag_its_own_patterns() -> None:
    document = discover.inventory(ROOT / "skills" / "repo-doctor")
    assert "secret-shape" not in signal_ids(document)
    assert "invalid-skill-frontmatter" not in signal_ids(document)
    skill = document["agent_harness"]["skills"][0]
    assert skill["valid"] is True
    assert skill["path"] == "SKILL.md"
