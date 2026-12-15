# repo-doctor

An [Agent Skill](https://agentskills.io/specification) that audits a software repository, fixes what it can prove, and checks the result again before it delivers the change.

It exists because a long audit prompt still depends on the agent remembering every step, inventing commands, and deciding on its own to push. repo-doctor turns that work into a short procedure, domain references loaded only when the repository needs them, and two standard-library scripts that do not change based on how the model phrases a finding.

## What it does

Given a repository, the agent:

1. Classifies the request into a mode and writes down what was authorized.
2. Inventories the tree with `scripts/discover.py` instead of assuming a language, framework, or cloud.
3. Runs the project's own test, lint, typecheck, and build commands and records the exit codes.
4. Fixes causes in small batches when the user asked for fixes, then re-runs the checks those batches can affect.
5. Reads the diff again, writes a report that separates passed, failed, and not-run, and delivers git under an explicit permission boundary.

It covers architecture and code quality, technical debt, infrastructure as code and drift, security and supply chain, CI/CD and local setup, tests and reliability, performance and operational readiness, documentation accuracy, and the agent harness (`AGENTS.md`, `CLAUDE.md`, Cursor rules, skills, MCP config, hooks). It does not apply that whole list to every repository. Discovery decides what is present.

## How this differs from a code-review prompt

A review prompt produces opinions. repo-doctor is a harness:

- The procedure is fixed: discover, baseline, prioritize, fix one cause at a time, re-check, report, deliver.
- Stack-specific facts come from the repository. The skill does not assume Node, Python, Terraform, or GitHub.
- `scripts/discover.py` is deterministic. Its signals are labeled heuristics. A missing signal is not a clean bill of health.
- `scripts/check_report.py` rejects a report that hides a skipped command inside a passed list.
- Git delivery defaults to a branch and a pull request. Pushing the default branch, deploying, and spending money require an explicit authorization in the user's message. Force-push and hook bypass are refused even then.

## Install

The skill directory is `skills/repo-doctor/`. Its name matches the `name` field, which the Agent Skills spec requires. The repository root is not the skill: a root `SKILL.md` would make installers package the tests and CI as well.

### Skills CLI

Requires Node.js 22.20 or later. This was tested with Node.js v22.24.0 and the [`skills`](https://github.com/vercel-labs/skills) CLI 1.11.0.

```bash
npx skills add 0xRuangsak/repo-doctor --skill repo-doctor -a claude-code -a codex -a cursor
```

Add `-g` to install for every project instead of the current one. Add `-y` to skip prompts. The default method symlinks Claude Code at `.claude/skills/repo-doctor` to the shared copy in `.agents/skills/repo-doctor`. Codex and Cursor read that shared copy. Pass `--copy` to copy the files instead.

That command reads the default branch. It was run against `https://github.com/0xRuangsak/repo-doctor.git` on 15 December 2026 after this release was on `main`: `--list` found only `repo-doctor`, and the install above wrote `.agents/skills/repo-doctor` with Claude Code symlinked to it. `skills-ref validate` passed on that installed copy. To install from a local checkout instead:

```bash
npx skills add /path/to/repo-doctor --skill repo-doctor -a claude-code -a codex -a cursor
```

### Copy the directory

```bash
git clone https://github.com/0xRuangsak/repo-doctor.git
mkdir -p ~/.claude/skills ~/.agents/skills ~/.codex/skills ~/.cursor/skills
cp -R repo-doctor/skills/repo-doctor ~/.claude/skills/repo-doctor
cp -R repo-doctor/skills/repo-doctor ~/.agents/skills/repo-doctor
cp -R repo-doctor/skills/repo-doctor ~/.codex/skills/repo-doctor
cp -R repo-doctor/skills/repo-doctor ~/.cursor/skills/repo-doctor
```

You do not need every destination. Use the ones for the agents you run. Current docs: Claude Code reads `~/.claude/skills` and `.claude/skills`. Codex reads `.agents/skills` and `~/.agents/skills`, and still reads the legacy `~/.codex/skills`. Cursor reads `.agents/skills`, `.cursor/skills`, the user-level copies of those, and the Claude and Codex directories for compatibility.

## What was verified

Verified on Linux, 15 December 2026, in the environment that prepared this release:

- `skills-ref` 0.1.0, installed from [agentskills](https://github.com/agentskills/agentskills) commit `83021e2be457a9b6679148719c1f6074f0ad975e`, reported `Valid skill: skills/repo-doctor`.
- `npx skills add 0xRuangsak/repo-doctor --skill repo-doctor --list` against GitHub `main` found one skill, `repo-doctor`. The same command with `-a claude-code -a codex -a cursor -y` installed `.agents/skills/repo-doctor` and symlinked `.claude/skills/repo-doctor` to it. `skills-ref validate` passed on that copy.
- The same CLI against a local checkout, with `--copy`, wrote real directories at both `.agents/skills/repo-doctor` and `.claude/skills/repo-doctor`. The installed tree contained `SKILL.md`, `scripts/`, and `references/` only. `--list` on the local checkout did not list the fixture tree.
- The four `cp -R` commands above were run into a temporary home directory. Each destination had `SKILL.md` and `scripts/discover.py`.
- `python3 -m pytest` and `python3 -m ruff check skills tests` passed. The commands and fixture results are in [Validation](#validation) below.

Not verified here: launching Claude Code, Codex, or Cursor and watching the skill trigger. Those products were not installed in the release environment. Their current docs describe the directories above, so loading is expected, not demonstrated.

The skills CLI can target other agents. Those targets were not installed or tested.

## Example invocations

- "Audit this repository and fix all actionable issues." Mode: audit-and-fix. Does not push to the default branch.
- "Prepare this AI-generated project for production." Mode: full hardening. Placeholders and tests that cannot fail stay suspect until the code is read.
- "Find infrastructure that is not managed through IaC." Mode: audit-only, scoped to infrastructure. Does not add a tool unless you also ask for a fix.
- "Improve this repository's agentic development harness." Mode: agent-harness. Edits stay on instruction and agent-config files.
- "Audit this project, fix the issues, validate everything, and push the changes to main." Mode: audit-and-fix, and that sentence authorizes a normal push to the default branch after the checks pass. It does not authorize a force-push, a hook bypass, a deploy, or an infrastructure apply.

## Modes

| Mode | When | Writes |
| --- | --- | --- |
| `audit-only` | Review, assess, or find, with no fix requested | No |
| `audit-and-fix` | Fix or remediate. This is the default when a fix is requested and production hardening is not | Yes, for critical, high, and verifiable medium findings |
| `full-hardening` | Production-ready or harden | Yes, including supply chain, CI, docs, and operational gaps the repo actually has |
| `agent-harness` | Agent instructions, rules, skills, MCP, or hooks | Yes, limited to that harness |

## Workflow

Discover the tree, run the baseline commands, order findings by severity and what can be verified here, then either stop (audit-only) or fix one cause at a time. After the last batch the agent runs discovery again, re-runs the baseline, and reviews the full diff. The report is checked with `scripts/check_report.py`. Git follows [skills/repo-doctor/references/git-delivery.md](skills/repo-doctor/references/git-delivery.md).

Domain checklists live in `skills/repo-doctor/references/` and are opened only for the areas under judgment.

## What it checks

The script records manifests, lockfiles, test and lint commands, CI, Dockerfiles, Terraform and other infrastructure files, and agent-harness files. Heuristics include a missing lockfile, a README command whose tool is not in the repo, `pull_request_target`, unpinned GitHub Actions, a floating container tag, a tracked or present env file (contents not read), a constant-success auth function, contradictory agent entrypoints, and instructions that tell an agent to skip tests or force-push. The agent is told to confirm or reject each heuristic from the files.

The references then ask the agent to look at architecture, infrastructure drift, dependency pinning, workflow permissions, tests that cannot fail, operational gaps, docs that describe commands which were not run, and agent instructions that disagree.

## Safety boundaries

- Default delivery is local commits on a branch, then a pull request if the branch can be pushed.
- A push to the default branch requires an explicit request such as "push to main". "Ship it" or "commit" is not that request.
- Force-push, including `--force-with-lease`, is refused. So is `--no-verify` and any bypass of branch protection.
- The skill does not apply or destroy infrastructure, create paid resources, or deploy unless the user explicitly authorized that command.
- Secrets are not committed and are not pasted into the report. Removing a tracked secret does not rotate it; the report says so.
- Results the agent did not run are marked not-run. The skill forbids fabricated passes.

## Example output

Two different things are shown here. They are not interchangeable.

A real text inventory of `tests/fixtures/healthy`, run from this repository on 15 December 2026:

```text
repo-doctor discovery
schema_version: 1
root: /workspace/tests/fixtures/healthy
languages: python
package_managers: python (pyproject.toml)
commands.test: python -m pytest
commands.lint: none
commands.typecheck: none
commands.build: none
signals: 0
```

The `root` line is the absolute path on that machine. The same command against isolated copies of the other fixtures (copies, so the parent git repo did not change env-file classification) produced these heuristic rows:

| Fixture | Rows | What the ids were |
| --- | ---: | --- |
| `healthy` | 0 | none |
| `ai-generated-app` | 8 | missing CI, license, lockfile, and tests; placeholder auth; a placeholder comment; README commands for the start and test scripts that do not exist |
| `no-iac` | 1 | manual cloud-console language and no cloud infrastructure-as-code files |
| `poor-docs` | 3 | README commands for Poetry and Flask, which the project does not use |
| `weak-cicd-security` | 10 | `pull_request_target`, `permissions: write-all`, `actions/checkout@v4`, `continue-on-error`, `FROM python:latest`, an env file present on disk, plus missing lockfile, README, tests, and license |
| `poor-agent-harness` | 6 | two agent entrypoints, an MCP filesystem server rooted at `/`, and instructions to skip tests or force-push |

These rows are not a finished audit. A finished audit is a report. [examples/sample-audit-report.md](examples/sample-audit-report.md) is a **fictional** report that shows the required shape, including separate passed, failed, and not-run sections. The commands in that file were not executed.

## Validation

From a clean checkout, after `python3 -m pip install -r requirements-dev.txt`:

```bash
python3 -m ruff check skills tests
python3 -m pytest
```

Both passed on Python 3.12.3 during release preparation: ruff reported no issues, pytest reported 31 passed. The spec validator command is in [AGENTS.md](AGENTS.md). It passed against `skills/repo-doctor`. Discovery of this repository with `tests/fixtures` excluded reported 0 signals.

Continuous integration on GitHub runs the same lint and tests, the pinned `skills-ref` validator, and an external link check.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The repository's own agent instructions are [AGENTS.md](AGENTS.md). Security reports go through [SECURITY.md](SECURITY.md).

## Known limitations

- Discovery reads root manifests. Nested manifests are listed in `nested_manifests` and are not fully interpreted.
- Heuristics miss whole classes of defects and can be wrong. They are not a vulnerability scanner, a penetration test, or a dependency audit.
- The scripts were executed on Linux. They use the Python 3.11+ standard library and were not run on Windows or macOS.
- Ignored directories such as `node_modules`, `dist`, and Rust `target` are not scanned.
- The skill cannot validate a live cloud account, rotate a leaked credential, or observe CI on a remote it cannot reach. Those stay `not-run`.
- `skills-ref` is the reference validator. Its own README describes it as a demonstration library.
- Claude Code, Codex, and Cursor were not run against the installed skill here. Compatibility above is directory layout plus those products' docs.
- The skill is instructions plus two scripts. A model can still ignore an instruction. The scripts make the inventory and the report shape checkable; they do not sandbox the agent.
