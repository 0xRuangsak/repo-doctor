# Prioritization

Read this after discovery and before choosing what to fix. Script severities are triage hints. Set the report severity from the code, the blast radius, and whether you can verify a fix here.

## Severity

- **Critical.** Exploitable exposure of credentials or user data, an authentication or authorization bypass on a sensitive path, or a defect that loses or corrupts data. Also a default-branch build that is already broken for a reason you can fix.
- **High.** A secret committed to the tree, an unbounded trust of untrusted CI input, a placeholder success path on a real request, or a deploy path that ships code the tests did not have to pass.
- **Medium.** A missing lockfile, a documented command that does not work, manual production infrastructure with no source of truth, tests that do not exercise the behavior they name, or agent instructions that contradict each other.
- **Low.** Naming, small duplication, missing changelog, style drift, and other issues that do not change behavior or safety.

Raise a heuristic when you can see the impact. Lower it when the signal is a false positive, and say why in the report.

## Order

1. Stop-the-line items: secrets in the diff you are about to commit, data loss, and auth bypass.
2. Failures of the baseline commands you were able to run.
3. High findings with a local, testable fix.
4. Medium findings inside the selected mode.
5. Low findings only in files you are already editing.

Do not start a rename sweep while a high finding is open. Do not widen an `audit-and-fix` run into a new platform.

## What is actionable here

A finding is actionable when the repository contains the evidence, the fix preserves intended behavior, and you can run a check that would fail if the fix were wrong. Everything else is a documented risk: missing credentials, a live environment you must not touch, or a product decision the code does not answer.

## Mode limits

`audit-only` records this order and changes nothing.

`audit-and-fix` implements critical, high, and verifiable medium items.

`full-hardening` also covers supply chain, CI, docs, and operational gaps that the repository actually has.

`agent-harness` orders harness defects first and does not pull application work in behind them.
