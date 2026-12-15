# AGENTS.md

This repository publishes the `repo-doctor` Agent Skill. The skill an agent should follow when auditing some other repository is `skills/repo-doctor/SKILL.md`. This file is only for working on repo-doctor itself.

Claude Code reads this file when the checkout has no `CLAUDE.md`. There is no second instruction file on purpose.

## Commands

From the repository root, with the dev tools in `requirements-dev.txt` installed:

```bash
python3 -m ruff check skills tests
python3 -m pytest
```

`make check` runs both. To validate the skill against the Agent Skills reference library, install that commit and call its CLI entry point:

```bash
python3 -m pip install "git+https://github.com/agentskills/agentskills.git@83021e2be457a9b6679148719c1f6074f0ad975e#subdirectory=skills-ref"
python3 -c "import sys; from skills_ref.cli import main; sys.argv=['skills-ref','validate','skills/repo-doctor']; raise SystemExit(main())"
```

## Boundaries

- `tests/fixtures/` holds deliberately unhealthy repositories. Do not clean them up. Change a fixture only when discovery behavior should change, and update the test that locks that behavior.
- Do not force-push. Do not skip git hooks. Do not commit secrets. The `.env` under `tests/fixtures/weak-cicd-security/` is a fake fixture and stays.
- Do not push to the default branch unless the user explicitly asked for that push.
- `examples/sample-audit-report.md` is a format example. It is not a measured audit. Do not present it as one.

## Layout

Keep `skills/repo-doctor/SKILL.md` under 500 lines. Point it at every file in `references/` and `scripts/`. Do not add markdown links from one reference file to another. The scripts use only the Python 3.11+ standard library.
