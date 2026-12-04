#!/usr/bin/env python3
"""tools/scan_legacy_test_references.py

Count executable legacy-surface references in test files: import statements, mock patch
targets, and retired-name literals. Path prose in a docstring is counted separately so a
homonym or a prose-only hit is not mistaken for a real dependency (issue-to-plan Step 3
consumer scan, `rules/ai-execution.md` Repository Tool Usage #8).

Read-only: it prints counts per file, one line per file, and never modifies anything.

Usage:
    uv run python tools/scan_legacy_test_references.py [test_file ...]
    uv run python tools/scan_legacy_test_references.py            # scan tests/

Exit codes:
    0  counts printed
    1  no readable file was scanned
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

LEGACY_NAMES = (
    "JsonlMemoryStore",
    "import_from_jsonl",
    "count_pinned",
    "pin",
    "unpin",
    "write_semantic",
    "memory_links",
    "pinned",
    "semantic",
    "MemoryEntry",
    "MemoryHit",
    "MemoryQuery",
    "MemoryType",
    "SourceType",
    "MemoryServices",
    "MemoryDeleteStore",
    "MemoryDeleteResult",
    "prune_old_memories",
    "memory_jsonl_dir",
    "memory_retention_days",
    "memory_max_pinned",
    "memories_fts",
    "memories_vec",
    "MemoryAction",
    "MemoryConsistencyError",
    "config_path",
    "count_ops",
    "jsonl",
    "rebuild_ops",
    "import_ops",
    "pin_ops",
    "/memory",
)

IMPORT_RE = re.compile(r"^(from|import)\s+agent\.memory", re.M)
PATCH_RE = re.compile(r'patch\("agent\.memory')
DOCS_OR_COMMENT_RE = re.compile(r'^\s*(?:"""|#!|\(\s*issue|\[issue)', re.M)


def classify(path: Path) -> tuple[int, int, int]:
    """Return (import-or-patch hits, executable name hits, docstring-only hits)."""
    text = path.read_text(encoding="utf-8", errors="utf-8")
    imports = len(IMPORT_RE.findall(text)) + len(PATCH_RE.findall(text))
    exec_hits = 0
    prose_hits = 0
    docstring = text.split('"""', 2)[1] if text.count('"""') >= 2 else ""
    for line_no, line in enumerate(text.splitlines(), start=1):
        hits = sum(1 for name in LEGACY_NAMES if name in line)
        if not hits:
            continue
        if line.lstrip().startswith("#") or line in docstring.splitlines():
            prose_hits += hits
        else:
            exec_hits += hits
    return imports, exec_hits, prose_hits


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv[1:]]
    if not files:
        files = sorted((REPO_ROOT / "tests").rglob("*.py"))
    if not files:
        return 1
    total = 0
    for path in files:
        if not path.is_file():
            print(f"NOT-A-FILE {path}")
            continue
        imports, exec_hits, prose_hits = classify(path)
        if imports or exec_hits:
            total += 1
            print(
                f"{path.relative_to(REPO_ROOT)} import_or_patch={imports} "
                f"executable={exec_hits} prose={prose_hits}"
            )
    print(f"files_with_executable_reference={total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
