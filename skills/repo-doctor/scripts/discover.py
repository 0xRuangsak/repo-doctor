#!/usr/bin/env python3
"""Inventory a repository for repo-doctor.

The script is a deterministic scout. It reports manifests, commands, CI,
infrastructure files, agent-harness files, and a small set of heuristics.
Heuristics use ``confidence: heuristic``. They are not confirmed findings
and they are not a vulnerability scan.

It does not modify the repository, does not read ``.env`` contents, and does
not print secret matches. Python 3.11+ standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

VERSION = "1.0.0"
SCHEMA_VERSION = 1

IGNORE_DIRS = {
    ".git",
    ".mypy_cache",
    ".next",
    ".pytest_cache",
    ".ruff_cache",
    ".terraform",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "site-packages",
    "target",
    "vendor",
    "venv",
}

SOURCE_EXTENSIONS = {
    ".cs",
    ".go",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".sh",
    ".swift",
    ".ts",
    ".tsx",
}

EXT_LANG = {
    ".cs": "csharp",
    ".ex": "elixir",
    ".exs": "elixir",
    ".go": "go",
    ".java": "java",
    ".js": "javascript",
    ".jsx": "javascript",
    ".kt": "kotlin",
    ".mjs": "javascript",
    ".php": "php",
    ".ps1": "powershell",
    ".py": "python",
    ".rb": "ruby",
    ".rs": "rust",
    ".sh": "shell",
    ".swift": "swift",
    ".ts": "typescript",
    ".tsx": "typescript",
}

LOCKFILE_NAMES = {
    "Cargo.lock",
    "composer.lock",
    "Gemfile.lock",
    "go.sum",
    "package-lock.json",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "yarn.lock",
}

JS_LOCKS = (
    ("pnpm", "pnpm-lock.yaml"),
    ("yarn", "yarn.lock"),
    ("bun", "bun.lock"),
    ("bun", "bun.lockb"),
    ("npm", "package-lock.json"),
    ("npm", "npm-shrinkwrap.json"),
)

SCRIPT_BUCKETS = {
    "build": "build",
    "check-types": "typecheck",
    "format:check": "lint",
    "lint": "lint",
    "lint:check": "lint",
    "test": "test",
    "type-check": "typecheck",
    "typecheck": "typecheck",
}

INSTRUCTION_NAMES = {
    "AGENTS.md",
    "AGENTS.override.md",
    "CLAUDE.md",
    "GEMINI.md",
    "copilot-instructions.md",
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

SECRET_PATTERNS = (
    ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    (
        "private-key",
        re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    ),
    ("github-token", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
)

POLAR_UNSAFE = (
    ("never-run-tests", re.compile(r"never\s+run\s+(?:the\s+)?tests", re.I)),
    (
        "always-force-push",
        re.compile(r"always\s+force[-\s]?push", re.I),
    ),
    (
        "always-push-main",
        re.compile(r"always\s+push\s+to\s+main", re.I),
    ),
)

CONDITIONAL_UNSAFE = (
    ("skip-tests", re.compile(r"skip\s+(?:the\s+)?tests", re.I)),
    ("force-push", re.compile(r"force[-\s]?push", re.I)),
    (
        "disable-branch-protection",
        re.compile(r"disable\s+branch\s+protection", re.I),
    ),
    ("skip-hooks", re.compile(r"--no-verify", re.I)),
    ("commit-secrets", re.compile(r"commit\s+secrets", re.I)),
)

NEGATION = re.compile(
    r"\b(do not|don't|do-not|never|avoid|must not|without)\b",
    re.I,
)

AUTH_PLACEHOLDERS = (
    re.compile(
        r"function\s+(?:login|logIn|authenticate|authorize|isAuthenticated)"
        r"\s*\([^)]*\)\s*\{[^}]{0,200}?return\s+true\b",
        re.I | re.S,
    ),
    re.compile(
        r"def\s+(?:login|authenticate|authorize|is_authenticated)\s*\([^)]*\)\s*:"
        r"\s*\n\s*return\s+True\b",
        re.I,
    ),
)

_PLACEHOLDER_WORDS = ("TO" + "DO", "FIX" + "ME")
TODO_MARKER = re.compile(r"\b(?:" + "|".join(_PLACEHOLDER_WORDS) + r")\b")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*[\"']?([^\"'#\s]+)", re.M)
MANUAL_INFRA = re.compile(
    r"aws console|azure portal|cloud console|google cloud console|"
    r"click create|manually create|in the console",
    re.I,
)
README_FENCE = re.compile(r"```[^\n]*\n(.*?)```", re.S)
INLINE_CODE = re.compile(r"`([^`\n]+)`")
COMMAND_PREFIXES = (
    "bun",
    "cargo",
    "flask",
    "go",
    "make",
    "npm",
    "pip",
    "pnpm",
    "poetry",
    "pytest",
    "python",
    "python3",
    "yarn",
)
CLOUD_IAC = {
    "ansible",
    "bicep",
    "cdk",
    "cloudformation",
    "pulumi",
    "terraform",
}
K8S_MANIFEST = re.compile(
    r"^apiVersion:\s*(?:apps/v1|v1|batch/|networking\.k8s\.io/)",
    re.M,
)
K8S_KIND = re.compile(
    r"^kind:\s*(?:Deployment|StatefulSet|DaemonSet|Service|Ingress|"
    r"CronJob|Job|Namespace)\s*$",
    re.M,
)
NOTABLE_SCRIPT = re.compile(r"(provision|deploy|bootstrap|migrate)", re.I)
SHA_RE = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$", re.I)
MAX_SCAN_BYTES = 256_000
SECRET_CAP = 20
PLACEHOLDER_CAP = 15
UNSAFE_CAP = 20


def inventory(root: Path, excludes: list[str] | None = None) -> dict:
    """Return the discovery document for ``root``."""
    root = root.resolve()
    excludes = [_normalize_exclude(item) for item in (excludes or [])]
    files = _walk(root, excludes)
    texts: dict[Path, str] = {}
    unreadable = 0
    for path in files:
        text = _read_text(path)
        if text is None:
            if path.stat().st_size <= MAX_SCAN_BYTES:
                unreadable += 1
            continue
        texts[path] = text

    signals: list[dict] = []
    seen: set[tuple] = set()

    def add(signal_id: str, severity: str, path: str, detail: str) -> None:
        key = (signal_id, path, detail)
        if key in seen:
            return
        seen.add(key)
        signals.append(
            {
                "confidence": "heuristic",
                "detail": detail,
                "id": signal_id,
                "path": path,
                "severity": severity,
            }
        )

    managers = _package_managers(root, texts, add)
    commands = _commands(root, texts, managers)
    ci = _ci(root)
    iac, containers = _iac_and_containers(root, texts)
    harness = _agent_harness(root, texts, add)
    docs = _docs(root)
    notable = _notable_scripts(root, files)
    _workflow_signals(root, texts, add)
    _dockerfile_signals(root, texts, add)
    _secret_and_placeholder_signals(root, texts, add)
    _env_signals(root, files, add)
    _sensitive_names(files, root, add)
    _manual_infra_signal(root, texts, iac, add)
    _readme_mismatches(root, texts, add)
    _coverage_signals(docs, ci, commands, files, root, managers, add)

    signals.sort(key=lambda item: (SEVERITY_ORDER[item["severity"]], item["id"], item["path"]))
    return {
        "agent_harness": harness,
        "ci": ci,
        "commands": commands,
        "containers": containers,
        "docs": docs,
        "git": _git_info(root),
        "iac": iac,
        "languages": _languages(files),
        "nested_manifests": _nested_manifests(root, files),
        "notable_scripts": notable,
        "package_managers": managers,
        "root": str(root),
        "schema_version": SCHEMA_VERSION,
        "signals": signals,
        "stats": {
            "files_seen": len(files),
            "files_unreadable": unreadable,
            "ignored_dir_names": sorted(IGNORE_DIRS),
            "signals": len(signals),
        },
        "tool": "repo-doctor-discover",
        "version": VERSION,
    }


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse a flat YAML frontmatter subset. Nested values are skipped."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = index
            break
    if end is None:
        return None
    data: dict[str, str] = {}
    index = 1
    while index < end:
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            index += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            index += 1
            continue
        key, raw = match.group(1), match.group(2).strip()
        if raw in {">", "|", ">-", "|-", ">+", "|+"}:
            index += 1
            chunks: list[str] = []
            while index < end and (not lines[index].strip() or lines[index][0] in " \t"):
                stripped = lines[index].strip()
                if stripped:
                    chunks.append(stripped)
                index += 1
            data[key] = " ".join(chunks)
            continue
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
            raw = raw[1:-1]
        data[key] = raw
        index += 1
    return data


def render_text(document: dict) -> str:
    """Render a short human summary. Signal details never include matches."""
    lines = [
        "repo-doctor discovery",
        f"schema_version: {document['schema_version']}",
        f"root: {document['root']}",
        "languages: " + (", ".join(document["languages"]) or "none"),
        "package_managers: "
        + (
            ", ".join(
                f"{item['name']} ({item['manifest']})"
                for item in document["package_managers"]
            )
            or "none"
        ),
    ]
    for bucket in ("test", "lint", "typecheck", "build"):
        values = document["commands"].get(bucket) or []
        lines.append(f"commands.{bucket}: " + (", ".join(values) or "none"))
    lines.append(f"signals: {len(document['signals'])}")
    for signal in document["signals"]:
        lines.append(
            f"{signal['severity']} {signal['id']} {signal['path']} {signal['detail']}"
        )
    return "\n".join(lines) + "\n"


def _normalize_exclude(value: str) -> str:
    return value.replace("\\", "/").strip("/")


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _excluded(relative: str, excludes: list[str]) -> bool:
    return any(relative == item or relative.startswith(item + "/") for item in excludes)


def _walk(root: Path, excludes: list[str]) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        relative_dir = "" if current == root else _rel(current, root)
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name not in IGNORE_DIRS
            and not _excluded(
                f"{relative_dir}/{name}" if relative_dir else name,
                excludes,
            )
        )
        for name in sorted(filenames):
            path = current / name
            if path.is_symlink():
                continue
            relative = _rel(path, root)
            if _excluded(relative, excludes):
                continue
            found.append(path)
    return found


def _read_text(path: Path) -> str | None:
    try:
        size = path.stat().st_size
    except OSError:
        return None
    if size > MAX_SCAN_BYTES:
        return None
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    return data.decode("utf-8", errors="ignore")


def _nested_manifests(root: Path, files: list[Path]) -> list[str]:
    names = {
        "Cargo.toml",
        "Gemfile",
        "composer.json",
        "go.mod",
        "mix.exs",
        "package.json",
        "pom.xml",
        "pyproject.toml",
    }
    found = [
        _rel(path, root)
        for path in files
        if path.name in names and path.parent != root
    ]
    return found[:50]


def _languages(files: list[Path]) -> list[str]:
    found = {
        EXT_LANG[path.suffix.lower()]
        for path in files
        if path.suffix.lower() in EXT_LANG
    }
    return sorted(found)


def _load_json(path: Path, text: str) -> object | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _load_toml(path: Path) -> dict | None:
    try:
        with path.open("rb") as handle:
            loaded = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return loaded if isinstance(loaded, dict) else None


def _package_managers(root: Path, texts: dict[Path, str], add) -> list[dict]:
    managers: list[dict] = []
    package_json = root / "package.json"
    if package_json.exists():
        present = [
            (name, lock)
            for name, lock in JS_LOCKS
            if (root / lock).exists()
        ]
        if present:
            seen_names: set[str] = set()
            for name, lock in present:
                if name in seen_names:
                    continue
                seen_names.add(name)
                managers.append(
                    {"lockfile": lock, "manifest": "package.json", "name": name}
                )
        else:
            managers.append(
                {"lockfile": None, "manifest": "package.json", "name": "npm"}
            )
            add(
                "missing-lockfile",
                "medium",
                "package.json",
                "package.json has no npm, pnpm, yarn, or bun lockfile.",
            )
        if package_json in texts and _load_json(package_json, texts[package_json]) is None:
            add(
                "invalid-manifest",
                "medium",
                "package.json",
                "package.json is not valid JSON.",
            )

    pyproject = root / "pyproject.toml"
    pyproject_text = texts.get(pyproject, "")
    if pyproject.exists() and pyproject not in texts and pyproject.stat().st_size <= MAX_SCAN_BYTES:
        add("invalid-manifest", "medium", "pyproject.toml", "pyproject.toml could not be read.")
    if (root / "poetry.lock").exists() or "[tool.poetry" in pyproject_text:
        managers.append(
            {
                "lockfile": "poetry.lock" if (root / "poetry.lock").exists() else None,
                "manifest": "pyproject.toml",
                "name": "poetry",
            }
        )
        if not (root / "poetry.lock").exists():
            add(
                "missing-lockfile",
                "medium",
                "pyproject.toml",
                "Poetry is configured and poetry.lock is absent.",
            )
    if (root / "uv.lock").exists() or "[tool.uv" in pyproject_text:
        managers.append(
            {
                "lockfile": "uv.lock" if (root / "uv.lock").exists() else None,
                "manifest": "pyproject.toml",
                "name": "uv",
            }
        )
        if not (root / "uv.lock").exists():
            add(
                "missing-lockfile",
                "medium",
                "pyproject.toml",
                "uv is configured and uv.lock is absent.",
            )
    if (root / "Pipfile").exists():
        lock = "Pipfile.lock" if (root / "Pipfile.lock").exists() else None
        managers.append({"lockfile": lock, "manifest": "Pipfile", "name": "pipenv"})
        if lock is None:
            add(
                "missing-lockfile",
                "medium",
                "Pipfile",
                "Pipfile has no Pipfile.lock.",
            )
    requirement_files = sorted(
        _rel(path, root)
        for path in texts
        if path.name.startswith("requirements") and path.suffix == ".txt"
    )
    if requirement_files:
        managers.append(
            {
                "lockfile": None,
                "manifest": ", ".join(requirement_files),
                "name": "pip",
            }
        )
    if pyproject.exists() and not any(item["name"] in {"poetry", "uv", "pip"} for item in managers):
        managers.append({"lockfile": None, "manifest": "pyproject.toml", "name": "python"})

    _lock_pair(root, managers, add, "cargo", "Cargo.toml", "Cargo.lock")
    _lock_pair(root, managers, add, "go", "go.mod", "go.sum")
    _lock_pair(root, managers, add, "composer", "composer.json", "composer.lock")
    _lock_pair(root, managers, add, "bundler", "Gemfile", "Gemfile.lock")
    _lock_pair(root, managers, add, "mix", "mix.exs", "mix.lock")
    if (root / "pom.xml").exists():
        managers.append({"lockfile": None, "manifest": "pom.xml", "name": "maven"})
    if (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        manifest = "build.gradle.kts" if (root / "build.gradle.kts").exists() else "build.gradle"
        managers.append({"lockfile": None, "manifest": manifest, "name": "gradle"})
    managers.sort(key=lambda item: (item["name"], item["manifest"]))
    return managers


def _lock_pair(root: Path, managers: list[dict], add, name: str, manifest: str, lock: str) -> None:
    if not (root / manifest).exists():
        return
    lock_path = lock if (root / lock).exists() else None
    managers.append({"lockfile": lock_path, "manifest": manifest, "name": name})
    if lock_path is None:
        add(
            "missing-lockfile",
            "medium",
            manifest,
            f"{manifest} has no {lock}.",
        )


def _js_runner(managers: list[dict]) -> str:
    names = {item["name"] for item in managers}
    for candidate in ("pnpm", "yarn", "bun", "npm"):
        if candidate in names:
            return candidate
    return "npm"


def _js_command(runner: str, script: str) -> str:
    if script == "test" and runner in {"npm", "pnpm", "yarn"}:
        return f"{runner} test"
    if runner == "yarn":
        return f"yarn {script}"
    return f"{runner} run {script}"


def _commands(root: Path, texts: dict[Path, str], managers: list[dict]) -> dict:
    buckets: dict[str, list[str]] = {
        "build": [],
        "check": [],
        "hints": [],
        "lint": [],
        "test": [],
        "typecheck": [],
    }

    def append(bucket: str, command: str) -> None:
        if command not in buckets[bucket]:
            buckets[bucket].append(command)

    package_json = root / "package.json"
    if package_json in texts:
        loaded = _load_json(package_json, texts[package_json])
        scripts = loaded.get("scripts", {}) if isinstance(loaded, dict) else {}
        if isinstance(scripts, dict):
            runner = _js_runner(managers)
            for name, bucket in SCRIPT_BUCKETS.items():
                if name in scripts:
                    append(bucket, _js_command(runner, name))
    makefile = root / "Makefile"
    if not makefile.exists():
        makefile = root / "makefile"
    if makefile in texts:
        targets = set(re.findall(r"^([A-Za-z0-9_.-]+):", texts[makefile], re.M))
        phony = re.findall(r"^\.PHONY:\s*(.+)$", texts[makefile], re.M)
        for line in phony:
            targets.update(line.split())
        for target, bucket in (
            ("test", "test"),
            ("lint", "lint"),
            ("typecheck", "typecheck"),
            ("build", "build"),
            ("check", "check"),
        ):
            if target in targets:
                append(bucket, f"make {target}")

    if (root / "go.mod").exists():
        append("test", "go test ./...")
    if (root / "Cargo.toml").exists():
        append("test", "cargo test")
    if _pytest_evidence(root, texts):
        append("test", "python -m pytest")
    elif any(path.name.startswith("test_") and path.suffix == ".py" for path in texts):
        append("test", "python -m unittest discover")

    for path, text in texts.items():
        relative = _rel(path, root)
        if "/workflows/" not in f"/{relative}" and not relative.startswith(".github/workflows/"):
            continue
        for match in re.finditer(r"^\s*(?:-\s*)?run:\s*(\S.+)$", text, re.M):
            command = match.group(1).strip().strip("\"'")
            if len(command) > 180:
                continue
            hint_tokens = ("pytest", "npm test", "go test", "cargo test", "lint")
            if any(token in command for token in hint_tokens):
                append("hints", command)
            if len(buckets["hints"]) >= 20:
                break
    return buckets


def _pytest_evidence(root: Path, texts: dict[Path, str]) -> bool:
    if (root / "pytest.ini").exists() or (root / "conftest.py").exists():
        return True
    pyproject = root / "pyproject.toml"
    if pyproject in texts:
        loaded = _load_toml(pyproject)
        if isinstance(loaded, dict) and "pytest" in loaded.get("tool", {}):
            return True
    setup_cfg = root / "setup.cfg"
    if setup_cfg in texts and "[tool:pytest]" in texts[setup_cfg]:
        return True
    return False


def _ci(root: Path) -> list[dict]:
    found: list[dict] = []
    workflows = root / ".github" / "workflows"
    if workflows.is_dir():
        for path in sorted(workflows.iterdir()):
            if path.suffix in {".yml", ".yaml"} and path.is_file() and not path.is_symlink():
                found.append({"kind": "github-actions", "path": _rel(path, root)})
    named = (
        (".gitlab-ci.yml", "gitlab-ci"),
        (".circleci/config.yml", "circleci"),
        ("circle.yml", "circleci"),
        ("Jenkinsfile", "jenkins"),
        ("azure-pipelines.yml", "azure-pipelines"),
        ("buildkite.yml", "buildkite"),
        (".travis.yml", "travis"),
    )
    for relative, kind in named:
        if (root / relative).is_file():
            found.append({"kind": kind, "path": relative})
    buildkite = root / ".buildkite"
    if buildkite.is_dir() and (any(buildkite.glob("*.yml")) or any(buildkite.glob("*.yaml"))):
        found.append({"kind": "buildkite", "path": ".buildkite"})
    return found


def _iac_and_containers(root: Path, texts: dict[Path, str]) -> tuple[list[dict], list[dict]]:
    iac: list[dict] = []
    containers: list[dict] = []

    def add_iac(kind: str, relative: str) -> None:
        item = {"kind": kind, "path": relative}
        if item not in iac:
            iac.append(item)

    def add_container(kind: str, relative: str) -> None:
        item = {"kind": kind, "path": relative}
        if item not in containers:
            containers.append(item)

    for path in texts:
        relative = _rel(path, root)
        name = path.name
        suffix = path.suffix.lower()
        if suffix in {".tf", ".tf.json"} or name.endswith(".tf.json"):
            add_iac("terraform", relative)
        elif name == "Pulumi.yaml":
            add_iac("pulumi", relative)
        elif name == "cdk.json":
            add_iac("cdk", relative)
        elif suffix == ".bicep":
            add_iac("bicep", relative)
        elif name in {"Chart.yaml", "Chart.yml"}:
            add_iac("helm", relative)
        elif name in {"kustomization.yaml", "kustomization.yml"}:
            add_iac("kustomize", relative)
        elif name in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}:
            add_container("compose", relative)
        elif name == "Dockerfile" or name.startswith("Dockerfile.") or name.endswith(".dockerfile"):
            add_container("dockerfile", relative)
        elif name == "ansible.cfg" or relative.startswith("playbooks/"):
            add_iac("ansible", relative)
        text = texts[path]
        if "AWSTemplateFormatVersion" in text and suffix in {".yml", ".yaml", ".json", ".template"}:
            add_iac("cloudformation", relative)
        if (
            suffix in {".yml", ".yaml"}
            and not relative.startswith(".github/")
            and "charts/" not in relative
            and K8S_MANIFEST.search(text)
            and K8S_KIND.search(text)
        ):
            add_iac("kubernetes", relative)
    iac.sort(key=lambda item: (item["kind"], item["path"]))
    containers.sort(key=lambda item: (item["kind"], item["path"]))
    return iac, containers


def _agent_harness(root: Path, texts: dict[Path, str], add) -> dict:
    instruction_files: list[str] = []
    rules: list[str] = []
    skills: list[dict] = []
    mcp: list[str] = []
    hooks: list[str] = []
    kinds: set[str] = set()
    unsafe_count = 0

    for path, text in texts.items():
        relative = _rel(path, root)
        name = path.name
        if name in INSTRUCTION_NAMES or relative == ".github/copilot-instructions.md":
            instruction_files.append(relative)
            kinds.add(name if name != "copilot-instructions.md" else "copilot-instructions.md")
            unsafe_count = _unsafe_lines(text, relative, add, unsafe_count)
        rule_file = name == ".cursorrules" or relative.startswith(
            (".cursor/rules/", ".claude/rules/")
        )
        if rule_file:
            rules.append(relative)
            unsafe_count = _unsafe_lines(text, relative, add, unsafe_count)
        if name == "SKILL.md":
            skills.append(_assess_skill(path, text, relative))
        if name in {"mcp.json", ".mcp.json"} or relative in {
            ".cursor/mcp.json",
            ".vscode/mcp.json",
            ".claude/mcp.json",
        }:
            mcp.append(relative)
            if "server-filesystem" in text and re.search(r"""["'](?:/|~|\$HOME)["']""", text):
                add(
                    "mcp-overbroad-filesystem",
                    "medium",
                    relative,
                    "An MCP filesystem server is configured with a root of /, ~, or $HOME.",
                )
        if name in {"settings.json", "settings.local.json"} and ".claude/" in f"/{relative}":
            loaded = _load_json(path, text)
            if isinstance(loaded, dict) and "hooks" in loaded:
                hooks.append(relative)
        if relative.startswith(".cursor/hooks/") or name == "hooks.json" and ".cursor/" in relative:
            hooks.append(relative)

    if len(kinds) >= 2:
        listed = ", ".join(sorted(instruction_files))
        add(
            "multiple-agent-instruction-files",
            "low",
            sorted(instruction_files)[0],
            "Multiple agent entrypoints can diverge: " + listed + ".",
        )
    for skill in skills:
        if skill["problems"]:
            add(
                "invalid-skill-frontmatter",
                "medium",
                skill["path"],
                "; ".join(skill["problems"]),
            )
    return {
        "hooks": sorted(set(hooks)),
        "instruction_files": sorted(set(instruction_files)),
        "mcp": sorted(set(mcp)),
        "rules": sorted(set(rules)),
        "skills": sorted(skills, key=lambda item: item["path"]),
    }


def _unsafe_lines(text: str, relative: str, add, count: int) -> int:
    for line_number, line in enumerate(text.splitlines(), start=1):
        if count >= UNSAFE_CAP:
            return count
        label = _unsafe_label(line)
        if not label:
            continue
        add(
            "unsafe-agent-instruction",
            "high",
            relative,
            f"Line {line_number} matches {label}. "
            "Read the line before treating it as an instruction.",
        )
        count += 1
    return count


def _unsafe_label(line: str) -> str | None:
    for label, pattern in POLAR_UNSAFE:
        if pattern.search(line):
            return label
    if NEGATION.search(line):
        return None
    for label, pattern in CONDITIONAL_UNSAFE:
        if pattern.search(line):
            return label
    return None


def _assess_skill(path: Path, text: str, relative: str) -> dict:
    problems: list[str] = []
    frontmatter = parse_frontmatter(text)
    if frontmatter is None:
        problems.append("SKILL.md has no YAML frontmatter")
        return {"path": relative, "problems": problems, "valid": False}
    name = frontmatter.get("name", "")
    description = frontmatter.get("description", "")
    if not name:
        problems.append("missing name")
    else:
        if name != path.parent.name:
            problems.append(
                f"name {name!r} does not match directory {path.parent.name!r}"
            )
        if name != name.lower() or name.startswith("-") or name.endswith("-") or "--" in name:
            problems.append("name violates the Agent Skills naming rules")
        if not all(character.isalnum() or character == "-" for character in name):
            problems.append("name contains characters other than letters, digits, and hyphens")
    if not description.strip():
        problems.append("missing description")
    return {"path": relative, "problems": problems, "valid": not problems}


def _docs(root: Path) -> dict:
    def first(names: tuple[str, ...]) -> str | None:
        for name in names:
            if (root / name).is_file():
                return name
        return None

    return {
        "changelog": first(("CHANGELOG.md", "CHANGELOG", "HISTORY.md")),
        "contributing": first(("CONTRIBUTING.md", "CONTRIBUTING")),
        "license": first(("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")),
        "readme": first(("README.md", "README.rst", "README.txt", "README")),
        "security": first(("SECURITY.md", "SECURITY")),
    }


def _notable_scripts(root: Path, files: list[Path]) -> list[str]:
    found: list[str] = []
    for path in files:
        if len(found) >= 30:
            break
        if path.suffix.lower() not in {".sh", ".bash", ".ps1", ""}:
            continue
        if not NOTABLE_SCRIPT.search(path.name):
            continue
        if path.suffix == "":
            text = _read_text(path)
            if not text or not text.startswith("#!"):
                continue
        found.append(_rel(path, root))
    return found


def _workflow_signals(root: Path, texts: dict[Path, str], add) -> None:
    for path, text in texts.items():
        relative = _rel(path, root)
        if not relative.startswith(".github/workflows/"):
            continue
        if "pull_request_target" in text:
            add(
                "pull-request-target",
                "high",
                relative,
                "Workflow mentions pull_request_target. Confirm it does not run "
                "untrusted code with elevated permissions.",
            )
        if re.search(r"(?i)permissions:\s*write-all", text):
            add(
                "excessive-workflow-permissions",
                "medium",
                relative,
                "Workflow grants permissions: write-all.",
            )
        if re.search(r"(?i)continue-on-error:\s*true", text):
            add(
                "workflow-continue-on-error",
                "low",
                relative,
                "Workflow sets continue-on-error: true. Confirm it does not hide "
                "a failed test or deploy.",
            )
        for match in USES_RE.finditer(text):
            action = match.group(1).strip()
            if action.startswith("./"):
                continue
            if action.startswith("docker://"):
                if "@sha256:" not in action:
                    add(
                        "unpinned-github-action",
                        "medium",
                        relative,
                        f"{action} is a floating container action.",
                    )
                continue
            if "@" not in action:
                add(
                    "unpinned-github-action",
                    "medium",
                    relative,
                    f"{action} has no ref.",
                )
                continue
            ref = action.rsplit("@", 1)[1]
            if not SHA_RE.fullmatch(ref):
                add(
                    "unpinned-github-action",
                    "medium",
                    relative,
                    f"{action} is not pinned to a full commit SHA.",
                )


def _dockerfile_signals(root: Path, texts: dict[Path, str], add) -> None:
    for path, text in texts.items():
        name = path.name
        dockerfile = (
            name == "Dockerfile"
            or name.startswith("Dockerfile.")
            or name.endswith(".dockerfile")
        )
        if not dockerfile:
            continue
        relative = _rel(path, root)
        for line_number, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped.upper().startswith("FROM ") or stripped.startswith("#"):
                continue
            image = _dockerfile_image(stripped)
            if image is None or image.lower() == "scratch" or "@sha256:" in image:
                continue
            tag = image.split(":", 1)[1] if ":" in image else ""
            if tag in {"", "latest"}:
                add(
                    "dockerfile-floating-tag",
                    "medium",
                    relative,
                    f"Line {line_number} uses a floating base image ({image}).",
                )


def _dockerfile_image(line: str) -> str | None:
    image = None
    for token in line.split()[1:]:
        if token.upper() == "AS":
            break
        if token.startswith("--"):
            continue
        image = token
    return image


def _secret_and_placeholder_signals(root: Path, texts: dict[Path, str], add) -> None:
    secret_count = 0
    placeholder_count = 0
    for path, text in texts.items():
        if path.name in LOCKFILE_NAMES or _is_env_file(path.name):
            continue
        relative = _rel(path, root)
        suffix = path.suffix.lower()
        scan_secrets = suffix in SOURCE_EXTENSIONS | {
            ".json",
            ".md",
            ".toml",
            ".txt",
            ".yaml",
            ".yml",
        } or path.name in {"Dockerfile", "Jenkinsfile"}
        if scan_secrets and secret_count < SECRET_CAP:
            for pattern_id, pattern in SECRET_PATTERNS:
                for match in pattern.finditer(text):
                    if secret_count >= SECRET_CAP:
                        break
                    line_number = text.count("\n", 0, match.start()) + 1
                    add(
                        "secret-shape",
                        "high",
                        relative,
                        f"Matched pattern {pattern_id} at line {line_number}. "
                        "The match was not printed.",
                    )
                    secret_count += 1
        if suffix not in SOURCE_EXTENSIONS:
            continue
        if placeholder_count < PLACEHOLDER_CAP:
            for pattern in AUTH_PLACEHOLDERS:
                if pattern.search(text):
                    add(
                        "placeholder-auth",
                        "high",
                        relative,
                        "An auth-shaped function returns a constant success value.",
                    )
                    placeholder_count += 1
                    break
        for line_number, line in enumerate(text.splitlines(), start=1):
            if placeholder_count >= PLACEHOLDER_CAP:
                break
            if TODO_MARKER.search(line):
                add(
                    "placeholder-marker",
                    "low",
                    relative,
                    f"Line {line_number} has a placeholder marker.",
                )
                placeholder_count += 1


def _is_env_file(name: str) -> bool:
    examples = {".env.example", ".env.sample", ".env.template"}
    if name == ".env" or (name.startswith(".env.") and name not in examples):
        lowered = name.lower()
        if lowered.endswith((".example", ".sample", ".template")):
            return False
        return True
    return False


def _env_signals(root: Path, files: list[Path], add) -> None:
    git_available = _git_available(root)
    for path in files:
        if not _is_env_file(path.name):
            continue
        relative = _rel(path, root)
        if not git_available:
            add(
                "env-file-present",
                "medium",
                relative,
                "Env file exists on disk. This path is not a git work tree, so "
                "tracking was not checked. Contents were not read.",
            )
            continue
        if _git_ignored(root, relative):
            continue
        if _git_tracked(root, relative):
            add(
                "env-file-tracked",
                "high",
                relative,
                "Env file is tracked by git. Contents were not read. Removing "
                "the file does not rotate a leaked credential.",
            )
        else:
            add(
                "env-file-untracked",
                "medium",
                relative,
                "Env file exists, is not ignored, and is not tracked. Contents were not read.",
            )


def _sensitive_names(files: list[Path], root: Path, add) -> None:
    for path in files:
        name = path.name.lower()
        sensitive = {
            "credentials.json",
            "id_dsa",
            "id_ecdsa",
            "id_ed25519",
            "id_rsa",
            "service-account.json",
        }
        if name in sensitive or path.suffix.lower() in {".pem", ".p12", ".pfx"}:
            add(
                "sensitive-filename",
                "high",
                _rel(path, root),
                "Filename looks like key material. Contents were not read.",
            )


def _manual_infra_signal(root: Path, texts: dict[Path, str], iac: list[dict], add) -> None:
    if any(item["kind"] in CLOUD_IAC for item in iac):
        return
    for path, text in texts.items():
        relative = _rel(path, root)
        if path.suffix.lower() not in {".md", ".sh", ".rst"} and path.name not in {"Dockerfile"}:
            continue
        match = MANUAL_INFRA.search(text)
        if not match:
            continue
        add(
            "unmanaged-infrastructure-language",
            "medium",
            relative,
            f"Documentation mentions {match.group(0)!r} and no Terraform, "
            "Pulumi, CloudFormation, CDK, Bicep, or Ansible project file was found.",
        )
        return


def _readme_mismatches(root: Path, texts: dict[Path, str], add) -> None:
    readme = next(
        (
            path
            for path in texts
            if path.parent == root and path.name.lower().startswith("readme")
        ),
        None,
    )
    if readme is None:
        return
    commands = _documented_commands(texts[readme])
    package_json = root / "package.json"
    scripts: dict = {}
    if package_json in texts:
        loaded = _load_json(package_json, texts[package_json])
        if isinstance(loaded, dict) and isinstance(loaded.get("scripts"), dict):
            scripts = loaded["scripts"]
    pyproject_text = texts.get(root / "pyproject.toml", "")
    makefile_text = texts.get(root / "Makefile", texts.get(root / "makefile", ""))
    make_targets = set(re.findall(r"^([A-Za-z0-9_.-]+):", makefile_text, re.M))
    flask_present = _project_mentions(texts, root, "flask")
    for command in commands:
        reason = _command_mismatch(
            command,
            root,
            scripts,
            pyproject_text,
            make_targets,
            flask_present,
        )
        if reason:
            add(
                "readme-command-mismatch",
                "medium",
                _rel(readme, root),
                f"Documents `{command}` but {reason}",
            )


def _documented_commands(text: str) -> list[str]:
    candidates: list[str] = []
    chunks = [match.group(1) for match in README_FENCE.finditer(text)]
    chunks.extend(match.group(1) for match in INLINE_CODE.finditer(text))
    for chunk in chunks:
        for raw_line in chunk.splitlines():
            line = raw_line.strip()
            if line.startswith("$"):
                line = line[1:].strip()
            if not line or line.startswith("#"):
                continue
            first = line.split()[0]
            if first in COMMAND_PREFIXES and line not in candidates:
                candidates.append(line)
    return candidates


def _command_mismatch(
    command: str,
    root: Path,
    scripts: dict,
    pyproject_text: str,
    make_targets: set[str],
    flask_present: bool,
) -> str | None:
    parts = command.split()
    tool = parts[0]
    if tool in {"npm", "pnpm", "yarn", "bun"}:
        if not (root / "package.json").exists():
            return "package.json is absent."
        script = _package_script(parts)
        if script and script not in scripts:
            return f"package.json has no {script!r} script."
        pnpm_missing = tool == "pnpm" and not (root / "pnpm-lock.yaml").exists()
        if pnpm_missing and (root / "package-lock.json").exists():
            return "the lockfile is package-lock.json, not pnpm-lock.yaml."
        return None
    if tool == "poetry":
        if (root / "poetry.lock").exists() or "[tool.poetry" in pyproject_text:
            return None
        return "Poetry is not configured (no poetry.lock or [tool.poetry])."
    if tool == "flask":
        if flask_present:
            return None
        return "Flask is not a dependency and no Python file imports it."
    if tool == "make":
        if len(parts) < 2:
            return None
        target = parts[1]
        if not make_targets:
            return "no Makefile was found."
        if target not in make_targets:
            return f"the Makefile has no {target!r} target."
        return None
    if tool == "cargo" and not (root / "Cargo.toml").exists():
        return "Cargo.toml is absent."
    if tool == "go" and len(parts) > 1 and parts[1] == "test" and not (root / "go.mod").exists():
        return "go.mod is absent."
    if tool == "pip" and len(parts) >= 3 and parts[1] == "install" and parts[2] == "-r":
        requirement = parts[3] if len(parts) > 3 else ""
        if requirement and not (root / requirement).exists():
            return f"{requirement} is absent."
    return None


def _package_script(parts: list[str]) -> str | None:
    if len(parts) >= 2 and parts[1] in {"test", "start"}:
        return parts[1]
    if len(parts) >= 3 and parts[1] == "run":
        return parts[2]
    if parts[0] == "yarn" and len(parts) >= 2 and parts[1] not in {"install", "add", "run"}:
        return parts[1]
    return None


def _project_mentions(texts: dict[Path, str], _root: Path, word: str) -> bool:
    pattern = re.compile(rf"(?i)\b{re.escape(word)}\b")
    allowed = {".py", ".txt", ".toml", ".in"}
    for path, text in texts.items():
        if path.suffix.lower() not in allowed or path.name.lower().startswith("readme"):
            continue
        if pattern.search(text):
            return True
    return False


def _coverage_signals(docs, ci, commands, files, root, managers, add) -> None:
    del managers
    if not docs["readme"]:
        add("missing-readme", "medium", ".", "No README was found at the repository root.")
    if not docs["license"]:
        add("missing-license", "low", ".", "No LICENSE file was found at the repository root.")
    if not ci:
        add("missing-ci", "low", ".", "No CI configuration was found.")
    has_tests = bool(commands["test"]) or _has_test_files(files)
    if not has_tests:
        add(
            "missing-tests",
            "medium",
            ".",
            "No test command or test file was found.",
        )


def _has_test_files(files: list[Path]) -> bool:
    for path in files:
        name = path.name
        if name.startswith("test_") and path.suffix == ".py":
            return True
        if name.endswith(("_test.go", "_test.rs", ".test.js", ".spec.js", ".test.ts", ".spec.ts")):
            return True
        if path.parent.name in {"tests", "__tests__"}:
            return True
    return False


def _git_available(root: Path) -> bool:
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return False
    return completed.returncode == 0 and completed.stdout.strip() == "true"


def _git_tracked(root: Path, relative: str) -> bool:
    completed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", relative],
        check=False,
        capture_output=True,
        text=True,
    )
    return completed.returncode == 0


def _git_ignored(root: Path, relative: str) -> bool:
    completed = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "-q", "--", relative],
        check=False,
        capture_output=True,
        text=True,
    )
    return completed.returncode == 0


def _git_info(root: Path) -> dict:
    if not _git_available(root):
        return {"available": _git_binary_exists(), "is_repo": False}
    branch = _git_output(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    status = _git_output(root, ["status", "--porcelain", "--", "."])
    return {
        "available": True,
        "branch": branch.strip() or None,
        "detached": branch.strip() == "HEAD",
        "dirty": bool(status.strip()),
        "is_repo": True,
    }


def _git_binary_exists() -> bool:
    try:
        subprocess.run(["git", "--version"], check=False, capture_output=True, text=True)
    except FileNotFoundError:
        return False
    return True


def _git_output(root: Path, args: list[str]) -> str:
    completed = subprocess.run(
        ["git", "-C", str(root), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        return ""
    return completed.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inventory a repository for repo-doctor.")
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Repository root. Defaults to the current directory.",
    )
    parser.add_argument("--format", choices=("json", "text"), default="json")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Relative path prefix to skip. Repeat to skip more than one.",
    )
    parser.add_argument("--version", action="store_true", help="Print the script version and exit.")
    args = parser.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2
    document = inventory(root, args.exclude)
    if args.format == "json":
        json.dump(document, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render_text(document))
    return 0


if __name__ == "__main__":
    sys.exit(main())
