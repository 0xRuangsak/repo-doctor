# Architecture and code quality

Read this when you are judging structure, duplication, error handling, or unfinished implementation. Inspect the code before you describe its architecture.

## Look for

- One module that owns unrelated responsibilities, or a boundary so thin that every change crosses it.
- Copy-pasted logic, dead code, and dependencies that nothing imports.
- A function that returns success it did not earn: a constant `true`, an empty `catch`, a swallowed error, or a `TODO` on a path a user can hit.
- Hard-coded hosts, accounts, or modes that make one environment the only one that works.
- Input accepted at a trust boundary with no validation.
- Shared mutable state updated from concurrent callers without a scheme you can point at.
- A new abstraction, layer, or package that has a single caller and no invariant to protect.

## Decide

Preserve behavior the repository's tests and docs actually rely on. When the structure is the problem, move code along the boundary the runtime already has. Prefer deleting an unused path over wrapping it.

A placeholder on a live path is a defect, not a style nit. Replace it with the real check or with an explicit failure. Do not leave a comment that says the check will exist later.

Do not introduce a framework, a message bus, or a generic plugin system because the current code is untidy. Do not split a small program into packages to match a diagram.

## Verify

When you change behavior, the batch includes a test that failed before the change. Re-run the baseline test command. If the repository has no test runner, say so, and add the smallest runner the stack already supports rather than a second stack.

Read the diff for an accidental API change. If you changed a public command or endpoint, update the doc in the same batch.
