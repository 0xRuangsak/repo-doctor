# Changelog

## 1.0.0 - 2026-12-15

First public release of the repo-doctor Agent Skill.

### Added

- `skills/repo-doctor/SKILL.md`, an execution harness for audit-only, audit-and-fix, full production hardening, and agent-harness work. The default delivery is a branch and pull request. A push to the default branch happens only when the invoking user explicitly authorizes it. Force-push, hook bypass, and branch-protection bypass are refused.
- On-demand references for prioritization, workflow, architecture, infrastructure as code, security and supply chain, CI/CD, testing, operations, documentation, the agent harness, git delivery, and the report format.
- `scripts/discover.py`, a Python 3.11+ standard-library inventory of languages, package managers, commands, CI, infrastructure, containers, and agent-harness files, plus conservative heuristics. Secret-shaped matches are not printed. `.env` contents are not read.
- `scripts/check_report.py`, a structural check that a report keeps passed, failed, and not-run separate.
- Fixture repositories and tests for an unhealthy generated app, a project with no infrastructure-as-code, weak CI and security, inaccurate docs, and a contradictory agent harness.
- CI that lints, tests, validates the skill with `skills-ref` at agentskills commit `83021e2be457a9b6679148719c1f6074f0ad975e`, and checks links.

### Limitations

Discovery heuristics are not a security audit. The skill was validated with the reference library, the skills CLI 1.11.0, and the test suite. Claude Code, Codex, and Cursor were not executed against the skill in the release environment.
