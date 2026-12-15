# Contributing

Issues and pull requests are welcome. Please keep the skill small enough that an agent can follow it, and keep claims in the README tied to a command you ran.

## Setup

Python 3.11 or newer. Install the dev tools and run the checks:

```bash
python3 -m pip install -r requirements-dev.txt
make check
```

The optional spec check is in `AGENTS.md`. Continuous integration installs `skills-ref` from the pinned commit in `.github/workflows/ci.yml` and validates `skills/repo-doctor`.

## What to change

- Procedure and permission rules belong in `skills/repo-doctor/SKILL.md`. If that file approaches 500 lines, move domain detail into `references/` and link it from `SKILL.md`.
- A reference file should stand on its own. Do not make the reader open a second reference to finish the task.
- Add a script only when the same check should be deterministic. Keep it on the standard library.
- New discovery behavior needs a fixture under `tests/fixtures/` and an assertion in `tests/test_discover.py`. Fixtures are supposed to look unhealthy.
- Do not add a second `SKILL.md`. Installers that search the whole tree can pick it up.

## Git

Use a branch and a pull request. Do not force-push. Do not commit credentials. The fake env file in the weak-CI fixture is intentional; do not replace it with a real token.
