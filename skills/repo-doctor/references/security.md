# Security and supply chain

Read this when you touch authentication, authorization, dependencies, CI privileges, containers, or anything that might be a secret. Describe the defect and the fix. Do not write an exploit, a payload, or steps that would attack a system.

## Secrets

Discovery reports secret-shaped lines without the match, and it does not read `.env` files. Open a suspected file only far enough to confirm the finding. In the report, name the file, the pattern id, and the line. Do not paste the secret.

If a real credential is tracked, remove it from the tree and tell the user it must be rotated. Deleting the file does not rotate it. Do not print the value in the commit message. If the secret is only in history and scrubbing history would force-push, do not rewrite history. Record that the value remains in git history and that rotation is required.

Do not commit `.env`, key files, or a "fixed" config that still contains the credential.

## Application controls

- Authentication that cannot fail, and authorization that trusts a client-supplied role or owner id.
- Queries or commands built by concatenating input. Use the language's parameterized API.
- Errors that include secrets, session tokens, or full request bodies in logs.
- Defaults that bind an admin surface to an open network, or that ship with a known password.
- Dependencies that are unpinned where the ecosystem has a lockfile. Commit the lockfile the existing package manager uses. Do not add a second package manager in the same change.

Run the ecosystem audit command only when it is already installed or is the project's own tool (`npm audit`, `pip-audit`, `cargo audit`, and similar). If it is not available, record `not-run`. Do not apply a blind major upgrade to silence an audit. Read the changelog for the bump you do make.

## CI and containers

- Workflow permissions wider than the job requires. Prefer the smallest token scope that the job's commands need.
- `pull_request_target` combined with a checkout of untrusted PR code and a token that can write. Split the workflow or drop the dangerous checkout. Do not "fix" this by disabling the workflow's tests.
- Third-party actions pinned to a moving tag. Pin to a full commit SHA. Record the tag you resolved in a comment if the file already documents tags that way.
- Container base images on `latest`, and containers that run as root for no stated reason.

## Agent tools

MCP servers, hooks, and agent settings are supply chain. A filesystem server rooted at `/` or a hook that auto-approves privileged commands is a finding. Narrow the path or the command. Do not add a new always-on hook that hides failures.

## Verify

Re-run discovery and confirm a secret value is absent from `git diff`. Re-run the test that covers the trust boundary you changed. If you could not run a scanner, say `not-run`. Do not claim the dependency tree is clean.
