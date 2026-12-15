# Testing and reliability

Read this when you change behavior, when discovery reports missing tests, or when a test file looks like it cannot fail.

## Look for

- A critical branch with no test: authentication, authorization, persistence, and the bug you are fixing.
- A test that passes without asserting the outcome, mocks away the function under test, or skips on the only path that matters.
- Time, network, and order dependencies that fail only sometimes.
- Retries and idempotency that are commented as present and absent in the code.
- Migrations that can run twice, or a write path that leaves partial data when a later step fails.

## Changes

Add the smallest test that fails before the fix and passes after it. Use the runner the repository already has. If there is no runner, add the conventional one for that stack and wire it to the same command CI will run.

Test the failure path you care about: a rejected login, a bad input, a missing record. Do not add a snapshot of an entire object unless the snapshot is the contract.

Do not lower coverage thresholds, delete assertions, or mark a test skipped to make the suite green. Do not point tests at production.

## Data

If you touch a migration, include a test or a dry run that the project already supports. Do not run a destructive migration against a shared database. If the only check is against a live database you cannot reach, record `not-run`.

## Verify

Run the full test command you discovered, not only the new file, when the suite is small enough to run here. If the suite needs services you do not have, run the part that can run and record the rest as `not-run` with the missing service named.
