#!/usr/bin/env python3
"""check_tool_descriptions_sync.py — Verify tools/TOOL_DESCRIPTIONS.md lists every tools/*.py file.

TOOL_DESCRIPTIONS.md is tools/'s own inventory doc. It is exactly as prone to
drift as any other documentation in this repo: a script can be added to
tools/ without updating it, or removed while a stale mention lingers. This
checker applies the same "compare the doc against the live directory" pattern
used by tools/generate_reference_table.py and tools/check_mcp_docs_consistency.py to
tools/ itself.

It also verifies that every `tools/<name>.py` path or `python -m tools.<name>`
module referenced from CI/hook configuration (`.github/workflows/*.yml`,
`.pre-commit-config.yaml`, `tox.ini`) still exists, so a tool rename cannot leave
a workflow command or `paths:` trigger pointing at a file that is gone.

It also enforces the `<verb>_<target>.py` naming convention: the first word of a public tool
(a file not starting with `_`) must be in `ALLOWED_VERBS`. `manage` and `run` say little about
what a tool does, so the tools that use them are listed in `WEAK_VERB_TOOLS` with a reason; an
entry for a tool that is gone or now uses an allowed verb is reported as stale.

Usage:
    python tools/check_tool_descriptions_sync.py
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
DESCRIPTIONS_DOC = TOOLS_DIR / "TOOL_DESCRIPTIONS.md"

_BACKTICKED_PY_RE = re.compile(r"`([a-zA-Z0-9_]+\.py)`")

# `tools/<name>.py` paths and `-m tools.<name>` modules in CI/hook configuration.
_CONFIG_TOOL_REF_RE = re.compile(r"tools/([A-Za-z0-9_]+)\.py|-m tools\.([A-Za-z0-9_]+)")
_CONFIG_GLOBS = (".github/workflows/*.yml", ".pre-commit-config.yaml", "tox.ini")

# Files intentionally excluded from the "must be documented" requirement.
_EXEMPT = frozenset({"__init__.py"})

# First words a public tool name may start with (the `<verb>` of `<verb>_<target>.py`).
ALLOWED_VERBS = frozenset(
    "amend append apply audit backtick build check classify clear close compare complete "
    "compute detect fill finalize find finish fix generate list locate mark move normalize propose remove rename render "
    "replace retarget scan select set split summarize sweep sync verify view write".split()
)

# Public tools whose first word is a weak verb, each with the reason it is kept (a rename needs
# the maintainer's confirmation because every workflow, hook, and doc names these files).
WEAK_VERB_TOOLS = {
    "manage_binaries.py": "umbrella over several binary-file subcommands; widely referenced",
    "manage_frontmatter.py": "umbrella over several frontmatter subcommands; widely referenced",
    "manage_workitem_stage.py": "umbrella over the work item stage subcommands; widely referenced",
    "run_embed_workers_benchmark.py": "runs the embedding worker-count benchmark pass over a scratch corpus; measurement tooling, not a check with a checker verb",
    "run_refactor_validation.py": "runs the fixed per-file refactor validation sequence of rules/toolchain.md; named by tests, not by a skill",
    "run_validation_gates.py": "runs the gates a change needs; referenced by rules and hooks",
    "run_tests_at_ref.py": "runs named test node IDs in a temporary worktree at a ref; ad hoc baseline check",
    "run_tests_isolated.py": "ad hoc: runs the documented selection in its own namespace",
}


def _live_tool_files() -> set[str]:
    return {p.name for p in TOOLS_DIR.glob("*.py") if p.name not in _EXEMPT}


def _documented_tool_files() -> set[str]:
    content = DESCRIPTIONS_DOC.read_text(encoding="utf-8")
    return set(_BACKTICKED_PY_RE.findall(content))


def find_dangling_config_references(
    repo_root: Path = REPO_ROOT,
) -> list[tuple[str, int, str]]:
    """Return `(config_file, line_no, tool_file)` for each reference to a missing tool."""
    live = {p.name for p in (repo_root / "tools").glob("*.py")}
    dangling: list[tuple[str, int, str]] = []
    for pattern in _CONFIG_GLOBS:
        for config in sorted(repo_root.glob(pattern)):
            lines = config.read_text(encoding="utf-8").splitlines()
            for line_no, line in enumerate(lines, start=1):
                for match in _CONFIG_TOOL_REF_RE.finditer(line):
                    name = f"{match.group(1) or match.group(2)}.py"
                    if name not in live:
                        rel = config.relative_to(repo_root).as_posix()
                        dangling.append((rel, line_no, name))
    return dangling


def find_naming_violations(
    names: set[str],
    allowed: frozenset[str] = ALLOWED_VERBS,
    weak: dict[str, str] | None = None,
) -> list[str]:
    """Errors for public tool names whose first word is not allowed, and for stale or
    reasonless allow-list entries."""
    weak_tools = WEAK_VERB_TOOLS if weak is None else weak
    public = {name for name in names if not name.startswith("_")}
    errors = [
        f"{name}: first word '{name.split('_')[0]}' is not an allowed verb "
        "(rename it, or add the verb to ALLOWED_VERBS / the tool to WEAK_VERB_TOOLS with a reason)"
        for name in sorted(public)
        if name.split("_")[0] not in allowed and name not in weak_tools
    ]
    for name, reason in sorted(weak_tools.items()):
        if name not in public:
            errors.append(
                f"{name}: WEAK_VERB_TOOLS entry for a tool that does not exist"
            )
        elif name.split("_")[0] in allowed:
            errors.append(f"{name}: WEAK_VERB_TOOLS entry, but its verb is allowed")
        if not reason.strip():
            errors.append(f"{name}: WEAK_VERB_TOOLS entry has no reason")
    return errors


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    return parser.parse_args([] if argv is None else argv)


def main(argv: list[str] | None = None) -> int:
    _parse_args(argv)
    if not DESCRIPTIONS_DOC.is_file():
        print(f"ERROR: {DESCRIPTIONS_DOC} not found.", file=sys.stderr)
        return 1

    live = _live_tool_files()
    documented = _documented_tool_files()

    undocumented = sorted(live - documented)
    stale = sorted(documented - live)

    for name in undocumented:
        print(
            f"[ERROR] {name}: exists in tools/ but is not mentioned in TOOL_DESCRIPTIONS.md"
        )
    for name in stale:
        print(
            f"[ERROR] {name}: mentioned in TOOL_DESCRIPTIONS.md but does not exist in tools/"
        )

    dangling = find_dangling_config_references()
    for config, line_no, name in dangling:
        print(
            f"[ERROR] {config}:{line_no}: references tools/{name}, which does not exist"
        )

    naming = find_naming_violations(live)
    for error in naming:
        print(f"[ERROR] {error}")

    total = len(undocumented) + len(stale) + len(dangling) + len(naming)
    if total:
        print(
            f"\nFound {total} error(s).",
            file=sys.stderr,
        )
        return 1

    print("No issues found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
