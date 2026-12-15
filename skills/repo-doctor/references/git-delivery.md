# Git delivery

Read this before creating a commit, pushing, or opening a pull request. `audit-only` does not reach this file's actions.

## Before you commit

1. `git status` and `git diff`. Confirm every path is one you meant to change.
2. Search the diff for keys, tokens, and `.env` contents. If you find any, remove them before the commit. Do not commit them and then delete them in a follow-up.
3. Leave unrelated user changes unstaged.
4. Do not change git config, remotes, or hooks.

Commits are logical. A message says the cause and the effect. Do not use one commit to mix an unrelated cleanup with a security fix.

## What you may push

Default: create a branch if you are on the default branch, commit there, and push that branch with an upstream (`git push -u`). Open a pull request when the forge credentials allow it. If they do not, leave the branch commits local and say so.

A bare "push" means push the feature branch you just created. It does not mean push the default branch.

Push the default branch only when the user's message explicitly authorized that push, for example "push to main" or "push the changes to main", and only after the definition of done holds. Use a normal push. If the remote rejects it, stop. Report the rejection. Do not force-push, do not delete branch protection, and do not use `--no-verify`.

These phrases do not authorize a default-branch push: "ship it", "commit", "open a PR", "deploy", or "merge when green".

## Refusals

Even when asked, do not:

- force-push, including `--force-with-lease`
- rewrite published history
- skip hooks
- bypass or disable branch protection
- push a commit that contains a secret

Say that you did not do it, and deliver the branch instead when that is still safe.

## After the push

Record the branch name, the commit hashes, and whether the pull request or the default-branch push succeeded. If you did not push, say `local commit` or `not a git operation`. Do not claim a remote update you did not observe.
