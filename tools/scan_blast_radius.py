#!/usr/bin/env python3
"""tools/scan_blast_radius.py

Count the direct importers of a planned target module, so a Plan's `Affected areas`
`Blast Radius` column can be written from a reproducible count instead of a guess.

For each target file the tool resolves the import path the repository actually uses
(`scripts/agent/services/models.py` -> `agent.services.models`), then counts the unique
files under `scripts/` and `tests/` whose import statements name it. A file is counted
once regardless of how many import lines it has.

Text search, never a verdict: it counts static imports only, so a module reached through
`importlib`, a plugin registry, or a string patch target is not counted. `Blast Radius`
remains the author's judgment; this tool supplies the numbers behind it.

Read-only: no network, nothing written except stdout.

Usage:
    python tools/scan_blast_radius.py scripts/db/maintenance.py [MORE_TARGETS ...]

Exit codes:
    0  counts printed for every target
    2  a target is not under `scripts/` or its import path cannot be resolved
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

IMPORT_STATEMENT_RE = re.compile(
    r"^\s*(?:from|import)\s+([A-Za-z0-9_.]+)(?:\s+import\s+(.+))?$", re.MULTILINE
)


def matches_import(module: str, names: str | None, dotted: str) -> bool:
    """Return True when an import statement names the target module."""
    if module == dotted or module.startswith(f"{dotted}."):
        return True
    parent, _, last = dotted.rpartition(".")
    if module == parent and names:
        imported = {name.strip().split(" as ")[0] for name in names.split(",")}
        return last in imported
    return False


def import_path(rel_path: Path) -> str:
    """Return the dotted import path a target file is reachable as."""
    if rel_path.parts[0] != "scripts" or rel_path.suffix != ".py":
        return ""
    parts = list(rel_path.parts[1:])
    parts[-1] = rel_path.stem
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def count_importers(
    dotted: str, self_path: Path, root: Path = REPO_ROOT
) -> tuple[int, int, list[str]]:
    """Return (scripts count, tests count, importer paths) naming the import path."""
    importers: list[str] = []
    for base in ("scripts", "tests"):
        for path in sorted((root / base).rglob("*.py")):
            rel = path.relative_to(root)
            if rel == self_path:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            hits = any(
                matches_import(module, names, dotted)
                for module, names in IMPORT_STATEMENT_RE.findall(text)
            )
            if hits:
                importers.append(rel.as_posix())
    scripts = [i for i in importers if i.startswith("scripts/")]
    tests = [i for i in importers if i.startswith("tests/")]
    return len(scripts), len(tests), importers


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    scan_root = root or REPO_ROOT
    failed = False
    for raw in args:
        rel = Path(raw)
        dotted = import_path(rel)
        if not dotted:
            print(f"cannot resolve import path for {raw}", file=sys.stderr)
            failed = True
            continue
        scripts, tests, importers = count_importers(dotted, rel, scan_root)
        print(f"{rel.as_posix()} ({dotted}): scripts={scripts} tests={tests}")
        for importer in importers:
            print(f"   {importer}")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
