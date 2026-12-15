# Documentation

Read this before you finish any mode that edits the repository, and during `audit-only` when you need to judge whether the docs are true.

## Look for

- Commands that fail, commands for tools the repo does not use, and features the code does not implement.
- An architecture section that names services or directories that are not there.
- Environment variables the code never reads, and variables the code reads that the docs never mention.
- A setup path that works only on the author's machine.
- Security or deploy steps that are aspirational.

## Changes

Run each command you leave in the README, or remove it. When a command cannot be run here, say `not-run` in the report and do not leave the command unqualified in the doc.

Document only the behavior you observed: what the project does, how to install it, how to test it, which env vars exist, and which limitations remain. For a service, include how it is deployed and how to roll back if those steps exist in the repo. Do not invent a production topology.

Keep contribution and agent instructions consistent with the commands CI runs. One setup story is enough.

## Verify

The definition of done in the workflow reference is the list. A doc change that adds a command requires that command's result in the validation section.
