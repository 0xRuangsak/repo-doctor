"""Spec, layout, and repository policy checks for the repo-doctor skill."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "repo-doctor"
SKILL_MD = SKILL_DIR / "SKILL.md"
DISCOVER = SKILL_DIR / "scripts" / "discover.py"

spec = importlib.util.spec_from_file_location("repo_doctor_discover_spec", DISCOVER)
discover = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(discover)

ALLOWED_FIELDS = {
    "allowed-tools",
    "compatibility",
    "description",
    "license",
    "metadata",
    "name",
}
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def _frontmatter() -> dict[str, str]:
    parsed = discover.parse_frontmatter(SKILL_MD.read_text(encoding="utf-8"))
    assert parsed is not None
    return parsed


def test_frontmatter_matches_the_agent_skills_spec() -> None:
    meta = _frontmatter()
    assert set(meta) <= ALLOWED_FIELDS
    assert "allowed-tools" not in meta
    assert meta["name"] == "repo-doctor"
    assert meta["name"] == SKILL_DIR.name
    assert 1 <= len(meta["description"]) <= 1024
    assert "Use when" in meta["description"]
    assert len(meta["compatibility"]) <= 500
    assert meta["license"] == "MIT"
    text = SKILL_MD.read_text(encoding="utf-8")
    assert 'version: "1.0.0"' in text
    assert 'author: "Ruangsak Patomwong"' in text


def test_skill_md_stays_within_the_recommended_size() -> None:
    assert len(SKILL_MD.read_text(encoding="utf-8").splitlines()) <= 500


def test_script_versions_match_the_skill() -> None:
    for name in ("discover.py", "check_report.py"):
        text = (SKILL_DIR / "scripts" / name).read_text(encoding="utf-8")
        assert 'VERSION = "1.0.0"' in text


def test_every_bundled_file_is_referenced() -> None:
    body = SKILL_MD.read_text(encoding="utf-8")
    for path in sorted((SKILL_DIR / "references").glob("*.md")):
        assert f"references/{path.name}" in body
    for path in sorted((SKILL_DIR / "scripts").glob("*.py")):
        assert f"scripts/{path.name}" in body


def test_references_do_not_chain() -> None:
    for path in (SKILL_DIR / "references").glob("*.md"):
        assert "](" not in path.read_text(encoding="utf-8")


def test_relative_skill_links_resolve() -> None:
    for path in [SKILL_MD, *SKILL_DIR.rglob("*.md")]:
        text = path.read_text(encoding="utf-8")
        for target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            relative = target.split("#", 1)[0]
            if not relative:
                continue
            assert (path.parent / relative).exists(), f"{path} links to missing {target}"


def test_only_one_skill_md_is_committed() -> None:
    found = [path.relative_to(ROOT).as_posix() for path in ROOT.rglob("SKILL.md")]
    assert found == ["skills/repo-doctor/SKILL.md"]


def test_github_actions_are_pinned() -> None:
    workflow_dir = ROOT / ".github" / "workflows"
    workflows = list(workflow_dir.glob("*.yml")) + list(workflow_dir.glob("*.yaml"))
    assert workflows, "expected a GitHub Actions workflow"
    for workflow in workflows:
        text = workflow.read_text(encoding="utf-8")
        uses = re.findall(r"uses:\s*(\S+)", text)
        assert uses
        for action in uses:
            assert "@" in action, action
            ref = action.rsplit("@", 1)[1]
            assert re.fullmatch(r"[0-9a-f]{40}", ref), action
