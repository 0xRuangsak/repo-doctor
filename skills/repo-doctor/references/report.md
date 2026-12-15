# Report

Read this before you write the final report. Write the report to a temporary file and run `scripts/check_report.py` on it. Do not commit the report unless the user asked for a file in the repository.

The checker enforces this shape. It does not know whether you ran the commands. You do.

```markdown
# <repository> audit

## Mode and authorization

Mode: `audit-and-fix`. Quote the user phrase that selected the mode and any phrase that authorized a push, deploy, or spend. If none did, say that push to the default branch was not authorized.

## Findings

- **high** — What is wrong, where, and the cause.

## Changes

- `path/you/changed`: what changed and the cause.

## Validation

### Passed

- `the command` — exit code and a factual summary.

### Failed

None.

### Not run

- `the command` — the tool or credential that was missing.

## Remaining risks

- What you did not fix, and what would make it actionable.

## Git delivery

Branch name, commit hashes, and whether a pull request or push happened. Use "not a git operation" when you did not commit.
```

## Rules

- Use `None.` alone when Findings, Changes, a validation subsection, or Remaining risks is empty.
- Finding bullets start with `**critical**`, `**high**`, `**medium**`, or `**low**`.
- Change bullets name a path in backticks.
- Passed, failed, and not-run stay in those subsections. A passed line is a command you ran. A failed line is a command you ran that did not succeed. A not-run line names the reason.
- Do not paste secrets. Do not write `TODO` or `FILL IN`.
- Git delivery must say whether the result was local commits, a pull request, a push, blocked, left uncommitted, or not a git operation.
- Separate what you verified from what you inferred. The discovery script's heuristics are not, by themselves, passed checks.
