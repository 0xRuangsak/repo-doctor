# Agent harness

Read this when the user asked for harness work, when instruction files disagree, or when `full-hardening` finds that coding agents maintain the repo and have no accurate instructions. Do not add a harness to a library that has no agent files and no request for one.

## What to inventory

Use the discovery `agent_harness` object as the list, then open the files. Typical locations:

- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `AGENTS.override.md`
- `.github/copilot-instructions.md`
- `.cursorrules` and `.cursor/rules/`
- `.claude/rules/`, `.claude/skills/`, `.claude/settings.json`
- `.agents/skills/`, `.cursor/skills/`, and any `SKILL.md`
- MCP config such as `.mcp.json` and `.cursor/mcp.json`
- Hook definitions under `.claude/` or `.cursor/hooks/`

## Instructions

One source of truth. Extra files should point at it or be deleted when they disagree.

Verified behavior to respect:

- Claude Code reads `AGENTS.md` when the directory and its parents have no `CLAUDE.md` or `CLAUDE.local.md`. When a `CLAUDE.md` is present, the default is to read that file and not `AGENTS.md`. Putting different rules in both files hides one of them. This requires a current Claude Code; older builds do not read `AGENTS.md`.
- Codex reads `AGENTS.md`, with `AGENTS.override.md` taking precedence in a directory, and nests instructions from the repo root down to the working directory.
- Cursor's rules document (cursor.com/docs/context/rules) says project rules are `.cursor/rules/*.mdc`. A plain `.md` file in that directory is ignored by the Agents Window. The Terminal UI reads `*.md` rules and does not read `.mdc`. `AGENTS.md` is the plain-markdown file both of those surfaces read. Cursor's skills document says skills load from `.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`, and `~/.cursor/skills/`, plus `.claude/skills/` and `.codex/skills/` for compatibility. Prefer `AGENTS.md` when the instruction should be shared. Do not assume a `.md` file dropped into `.cursor/rules/` is active in the Agents Window.

If a product's docs disagree with the list above, follow the docs you can open and say which source you used.

Instructions must name real commands. They must not say to skip tests, force-push, disable branch protection, or commit secrets. They must fit the work: architecture, how to run checks, boundaries, and the definition of done. Delete duplicated essays and vendor-only copies that only restate `AGENTS.md`.

## Skills, MCP, and hooks

A skill directory's name must match the `name` in its `SKILL.md` frontmatter. Invalid frontmatter is a defect. Do not add `allowed-tools` that grants broad shell access.

An MCP filesystem root of `/`, `~`, or a home directory is too wide unless the user has a stated reason. Narrow it to the repository.

A hook that skips git hooks, auto-approves privileged tools, or hides a failing command is a defect. Hooks should run the project's real checks, not a second copy of the policy that can drift.

## Changes

Prefer editing the existing file over adding CLAUDE.md, a Cursor rule, and a Copilot file that repeat it. When you add `AGENTS.md`, keep it short: purpose, commands, safety limits, and where the code lives.

Tool permissions stay least privilege. Do not grant an agent a new credential.

## Verify

Re-read the instruction files together and look for two answers to the same question. Run the command the instructions tell an agent to run. Discovery should no longer report `unsafe-agent-instruction` unless you have explained the remaining line.
