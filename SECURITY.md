# Security

## Reporting a vulnerability

Email the maintainer through the address published on the [GitHub profile for 0xRuangsak](https://github.com/0xRuangsak), or open a GitHub security advisory on this repository if that feature is enabled. Please do not include live credentials, customer data, or a proof-of-concept exploit in a public issue.

## What this repository does with secrets

`skills/repo-doctor/scripts/discover.py` inventories a tree. It does not read `.env` file contents. When it recognizes a high-confidence secret shape in source, the JSON output names the pattern and the line, not the match. Do not send the match itself when you report a bug.

The file `tests/fixtures/weak-cicd-security/.env` is a committed fixture. Its token value is fake. It exists so tests can see an env filename. It is not a credential.

## Hardening this skill asks for

The skill tells an agent to remove tracked secrets, pin dependencies and GitHub Actions, and narrow permissions. It refuses force-push, hook bypass, and a push to the default branch unless the invoking user explicitly authorized that push. Those limits are instructions to the agent. They are not a sandbox.
