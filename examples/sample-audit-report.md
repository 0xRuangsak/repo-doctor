# Example audit report

> **Example only.** This report is fictional. It shows the shape of a report `repo-doctor` asks an agent to write after a real run. The commands in the validation section were not executed. This is not an audit of repo-doctor, of northwind-notes, or of any real system.

## Mode and authorization

Mode: `audit-and-fix`. The request was "Audit this repository and fix all actionable issues." That sentence does not authorize a push to the default branch, a deploy, or a cloud change. Authorization recorded here is limited to local commits.

## Findings

Severities below are the auditor's, after reading the code. They are not copied from the discovery script.

- **high** — `login` in `src/app.js` returned true for every password. The cause was a placeholder left on the request path.
- **medium** — `package.json` listed dependencies and had no lockfile, so two installs could resolve different trees.
- **low** — `formatDate` was duplicated in `src/app.js` and `src/format.js`.

## Changes

- `src/app.js`: reject a missing password instead of returning success, and delete the placeholder. `tests/test_login.js` fails if every password is accepted.
- `package-lock.json`: added with the package manager the repository already used.

## Validation

### Passed

- `npm test` — exit 0, 3 tests passed, including the new login rejection test.
- `npm run lint` — exit 0.

### Failed

None.

### Not run

- `terraform validate` — the repository has no Terraform files and `terraform` is not installed.
- `npm audit` — not run; this example does not treat a missing network scan as a clean dependency tree.

## Remaining risks

- The service still has no deployment manifest. That was outside this fix. Nothing was deployed, so no credential was rotated.

## Git delivery

The example stops before any commit. This is not a git operation.
