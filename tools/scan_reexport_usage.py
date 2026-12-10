"""tools/scan_reexport_usage.py — Classify a facade module's names as body-used or re-export-only.

For a facade module, split the source into the top-level import block, the `__all__` block,
docstrings, and the executable body. A name that is imported from a family member and listed
in `__all__` but never referenced in the executable body is a facade re-export, so the question
becomes whether any consumer outside the owning family uses it. External consumers are counted
separately for `scripts/`, `tests/` and `tools/`, with the family members excluded so that
in-family imports are not counted as consumers. Docstring prose is excluded from the body count,
so a name mentioned only in narration is not recorded as a use.

Use: `issue-to-plan` Step 3 (removal-candidate confirmation). `--include-imported` also classifies
names that are imported but not listed in `__all__`, which is how a private name kept only for a tool
or a test is distinguished from one the facade itself uses. Read-only, no network, nothing written.
Exit 0 for a completed scan, 2 for a missing facade.

Usage:

    uv run python tools/scan_reexport_usage.py \
      --facade scripts/shared/mcp_dedup.py \
      --exclude scripts/shared/mcp_dedup_ledger.py --exclude scripts/shared/mcp_dedup_schema.py
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIRS = ("scripts", "tests", "tools")


@dataclass(frozen=True)
class Row:
    name: str
    status: str
    in_all: bool
    imported: bool
    body_uses: list[int] = field(default_factory=list)
    consumers: dict[str, list[str]] = field(default_factory=dict)

    @property
    def total_consumers(self) -> int:
        return sum(len(v) for v in self.consumers.values())

    def render(self) -> str:
        preview = [f"{d}:{v[0]}" for d, v in self.consumers.items()]
        return (
            f"{self.name} | {self.status} | in_all={self.in_all} "
            f"| imported_from_family={self.imported} | body_uses={len(self.body_uses)} "
            f"{sorted(self.body_uses)[:4]} | external_consumers={self.total_consumers} | {preview}"
        )


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--facade", required=True, help="Facade module path to classify."
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Family member excluded from the consumer counts (repeatable).",
    )
    parser.add_argument(
        "--dir",
        action="append",
        default=list(DEFAULT_DIRS),
        help="Directory scanned for consumers, relative to --root (repeatable).",
    )
    parser.add_argument(
        "--root",
        default=str(REPO_ROOT),
        help="Repository root used for the consumer scan.",
    )
    parser.add_argument(
        "--include-imported",
        action="store_true",
        help="Also classify names that are imported but not listed in `__all__`.",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def span(node: ast.stmt | ast.expr) -> range:
    end = node.end_lineno if node.end_lineno is not None else node.lineno
    return range(node.lineno, end + 1)


def docstring_lines(tree: ast.Module) -> set[int]:
    lines: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        ):
            continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            if isinstance(first.value.value, str):
                lines.update(span(first))
    return lines


def regions(tree: ast.Module) -> tuple[set[int], set[str], set[int], set[int]]:
    import_lines: set[int] = set()
    all_lines: set[int] = set()
    all_names: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import | ast.ImportFrom):
            import_lines.update(span(node))
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id != "__all__":
                continue
            all_lines.update(span(node))
            value = node.value
            elements = value.elts if isinstance(value, ast.List | ast.Tuple) else []
            for elt in elements:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    all_names.add(elt.value)
    return import_lines, all_names, all_lines, docstring_lines(tree)


def consumers(
    name: str, exclude: set[Path], dirs: list[str], root: Path
) -> dict[str, list[str]]:
    pattern = re.compile(rf"\b{re.escape(name)}\b")
    hits: dict[str, list[str]] = {}
    for d in dirs:
        base = root / d
        if not base.is_dir():
            continue
        found = [
            f"{py.relative_to(root)}:{line_no}"
            for py in sorted(base.rglob("*.py"))
            if "__pycache__" not in py.parts and py not in exclude
            for line_no, line in enumerate(
                py.read_text(encoding="utf-8").splitlines(), start=1
            )
            if pattern.search(line)
        ]
        if found:
            hits[d] = found
    return hits


def classify(
    facade: Path,
    exclude: set[Path],
    dirs: list[str],
    root: Path,
    include_imported: bool = False,
) -> list[Row]:
    tree = ast.parse(facade.read_text(encoding="utf-8"))
    import_lines, all_names, all_lines, prose_lines = regions(tree)
    imported_names = {
        alias.asname or alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.lineno in import_lines
        for alias in node.names
    }
    names = all_names | imported_names if include_imported else all_names
    lines = facade.read_text(encoding="utf-8").splitlines()
    rows: list[Row] = []
    for name in sorted(names):
        use_lines = [
            i + 1
            for i, line in enumerate(lines)
            if i + 1 not in import_lines
            and i + 1 not in all_lines
            and i + 1 not in prose_lines
            and re.search(rf"\b{re.escape(name)}\b", line)
        ]
        imported = name in imported_names
        rows.append(
            Row(
                name=name,
                status="body-used" if use_lines else "re-export-only",
                in_all=name in all_names,
                imported=imported,
                body_uses=sorted(use_lines),
                consumers=consumers(name, exclude | {facade}, dirs, root),
            )
        )
    return rows


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root).resolve()
    facade = Path(args.facade)
    if not facade.is_file():
        print(f"error: facade not found: {facade}", file=sys.stderr)
        return 2
    exclude = {root / p for p in args.exclude}
    rows = classify(facade.resolve(), exclude, args.dir, root, args.include_imported)
    print("\n".join(row.render() for row in rows))
    dead = [
        row.name
        for row in rows
        if row.status == "re-export-only" and row.total_consumers == 0
    ]
    print(
        f"\nimported for nothing (re-export-only with no external consumer, {len(dead)}): {sorted(dead)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
