# CI/CD and developer experience

Read this when the repository has workflows, or when a fix mode requires one because every change is currently unverified.

## Look for

- A test or lint step that uses `continue-on-error`, so a red job still looks green.
- Required checks that do not match the commands a developer can run locally.
- A deploy job on an untrusted pull request event, or a workflow that checks out PR code with write permissions.
- Unpinned actions, floating container tags used as CI images, and caches that can be poisoned by a pull request.
- A README setup that diverges from CI: different runtime versions, missing services, or a command that exists in only one of the two places.
- A failing workflow that nobody can act on because the log does not say what failed.

## Changes

Give the workflow the narrowest `permissions` block that its commands need. Pin actions to commit SHAs. The test job must fail the workflow when tests fail.

Prefer editing the existing workflow over adding a second CI system. If the repository is on GitHub and has no workflow, add one that runs the same test and lint commands you ran locally. If the repository is on another forge, follow that forge. Do not invent a GitHub Actions file for a GitLab project.

Do not add a deploy job. Deployment stays out of scope unless the user explicitly asked to change the deploy pipeline, and even then you do not invoke it against production as part of this skill.

Keep local setup reproducible: document the runtime version CI uses, and do not depend on an unnamed global tool.

## Verify

Parse the workflow file you edited. Re-run the same commands locally. If you cannot push, say that CI on the remote was not observed. Do not claim the GitHub checks passed unless you saw them pass.
