#!/usr/bin/env python3
"""tools/scan_legacy_test_references.py

Count executable references to a named surface in test files: import statements, mock patch
targets, and the name literals passed on the command line. Path prose in a docstring is
counted separately so a homonym or a prose-only hit is not mistaken for a real dependency
(issue-to-plan Step 3 consumer scan, `rules/ai-execution.md` Repository Tool Usage #8).

The retired names are arguments rather than a built-in list, so this tool is not itself an
owner of any retired name in the `tests/tools/test_legacy_memory_surface_inventory.py` fence.

Read-only: it prints counts per file, one line per file, and never modifies anything.

Usage:
    uv run python tools/scan_legacy_test_references.py --names <name> [--names <name>] ... [test_file ...]
    uv run python tools/scan_legacy_test_references.py --names <name> ...   # scan tests/

Exit codes:
    0  counts printed
    1  no name was given, or no readable file was scanned
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

IMPORT_RE = re.compile(r"^(from|import)\s+agent\.memory", re.M)
PATCH_RE = re.compile(r'patch\("agent\.memory')


def parse_args(argv: list[str]) -> tuple[tuple[str, ...], list[Path]]:
    """Return the names to search for and the files to scan, in command-line order."""

    names: list[str] = []
    files: list[Path] = []
    index = 0
    while index < len(argv):
        if argv[index] == "--names":
            index += 1
            if index >= len(argv):
                return (), []
            names.append(argv[index])
        else:
            files.append(Path(argv[index]))
        index += 1
    return tuple(names), files


def _docstring_range(text: str) -> range:
    """Source line numbers of the module docstring; empty when absent or unparsable."""

    try:
        body = ast.parse(text).body
    except SyntaxError:
        return range(0)
    first = body[0] if body else None
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
        and first.end_lineno is not None
    ):
        return range(first.lineno, first.end_lineno + 1)
    return range(0)


def classify(path: Path, names: tuple[str, ...]) -> tuple[int, int, int]:
    """Return (import-or-patch hits, executable name hits, docstring-only hits)."""

    text = path.read_text(encoding="utf-8", errors="utf-8")
    imports = len(IMPORT_RE.findall(text)) + len(PATCH_RE.findall(text))
    doc_range = _docstring_range(text)
    exec_hits = 0
    prose_hits = 0
    for number, line in enumerate(text.splitlines(), 1):
        hits = sum(1 for name in names if name in line)
        if not hits:
            continue
        if line.lstrip().startswith("#") or number in doc_range:
            prose_hits += hits
        else:
            exec_hits += hits
    return imports, exec_hits, prose_hits


def main(argv: list[str]) -> int:
    names, files = parse_args(argv)
    if not names:
        print(
            "usage: scan_legacy_test_references.py --names <name> [--names <name>] ... "
            "[test_file ...]",
            file=sys.stderr,
        )
        return 1
    if not files:
        files = sorted((REPO_ROOT / "tests").rglob("*.py"))
    total = 0
    for path in files:
        if not path.is_file():
            print(f"NOT-A-FILE {path}")
            continue
        imports, exec_hits, prose_hits = classify(path, names)
        if imports or exec_hits:
            total += 1
            shown = (
                path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
            )
            print(
                f"{shown} import_or_patch={imports} "
                f"executable={exec_hits} prose={prose_hits}"
            )
    print(f"files_with_executable_reference={total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
