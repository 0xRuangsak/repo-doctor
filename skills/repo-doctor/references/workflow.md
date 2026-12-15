# Workflow

Read this before the first edit, and again if a batch fails. `audit-only` does not edit; use the definition of done only to see what you could not verify.

## Baseline first

Keep the discovery JSON and the baseline command results. A later failure is a regression when the same command passed before your edit and failed after it. A command that failed before you started is not a regression; it is still your job to fix it when it is in scope, without making an unrelated command worse.

## Batches

Each batch has one cause. A batch may include the code, the test that pins the behavior, and the doc sentence the change makes false. It does not include a drive-by rename or a new framework.

Before editing a behavior, add or adjust a test that fails for the current cause when that is practical. Then change the code until that test and the previous baseline pass.

After each batch:

1. Re-run the tests and checks that cover the batch.
2. Look at `git diff` for secrets, unrelated files, and debug leftovers.
3. Only then start the next cause.

## Restore a failed batch

Restore the files from that batch with `git restore -- path` for unstaged work, or `git revert` for a commit you created. Do not use `git reset --hard` if the worktree contains anything you did not change. Do not revert the user's pre-existing work.

If you cannot see a safe fix, put the files back, record the blocker, and continue with a different finding.

## Definition of done

You are done only when every applicable line below is true, or you have recorded why it could not be executed:

- The project builds, or there is no build and you said so.
- The test command you found has been run, and you did not delete or weaken tests to get there.
- Lint, format, and typecheck commands you found have been run.
- You looked for committed secrets and did not add any.
- Infrastructure files you changed validate with a read-only command, or that command is `not-run` because the tool is absent.
- CI config you changed is YAML that parses, and you did not grant it broader permissions as a shortcut.
- The README commands you left in the file work, or the README no longer claims them.
- Agent instructions you left behind agree with each other and with the commands you ran.
- The diff has no generated junk, credentials, or unrelated user changes.
- Remaining material risks are written in the report as risks, not implied to be fixed.

## Re-audit

Run `scripts/discover.py` again after the last batch. Compare signals with the first run. A new high signal needs an explanation or a fix. Then read the complete diff once more before you commit.

## Do not

- Do not expand scope because a refactor would be more satisfying.
- Do not install infrastructure, create cloud resources, or spend money.
- Do not mark the task complete from a plan. The checks above are the completion criteria.
