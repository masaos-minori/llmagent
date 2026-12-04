#!/usr/bin/env python3
"""tools/fill_blast_radius.py

Write the `Affected areas` table of a Plan from the mechanical columns of
`tools/fill_affected_areas.py` plus the author judgment column.

The judgment rule is the one recorded in the Plan's `Design` section, derived from the
`Blast Radius` definitions of `rules/skill-runtime.md` Change-impact table:

- High: a target whose `grimp` direct fan-in names more than one owner module;
- Medium: a target with one owner module, and a file the graph cannot name (a TOML, YAML, or
  shell target, or a file under `tools/`), which is a single-owner inventory, configuration or
  gate file, unless `NON_GRAPH_HIGH` names it;
- Low: a target with fan-in 0, and every test row, since no production module imports a test.

Owners are read from the `scripts/` import graph built by `grimp` over the import-linter root
packages, the same graph `tools/scan_import_graph.py` uses, so a test file is never an owner.

Read-only unless `--apply` is given. `--apply` rewrites only the rows of the
`## Affected areas` table and never touches another section; `--dry-run` prints the diff.

Usage:
    uv run python tools/fill_blast_radius.py <plan> [--apply] [--dry-run]

Exit codes:
    0 table written, or the dry-run diff printed
    1 the Plan has no `## Affected areas` table, or the mechanical tool failed
    2 usage error
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import grimp

from tools.scan_import_graph import ROOT_PACKAGES, dotted

REPO_ROOT = Path(__file__).resolve().parents[1]
FILL_TOOL = REPO_ROOT / "tools" / "fill_affected_areas.py"

SECTION_HEADING = "## Affected areas"
TODO = "TODO: author judgment"

# Files the import graph cannot name. `config/agent.toml` is read by more than one owner
# module (`scripts/shared/config_loader.py` and `scripts/agent/services/config_validators.py`),
# so it is High; the remaining non-graph files have one owner and are Medium.
NON_GRAPH_HIGH = {"config/agent.toml"}


def mechanical_rows(plan: Path) -> list[str]:
    """Return the mechanical rows printed by `fill_affected_areas.py`."""
    done = subprocess.run(
        ["uv", "run", "python", str(FILL_TOOL), str(plan)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        print(done.stdout + done.stderr, file=sys.stderr)
        raise SystemExit(done.returncode)
    return [line for line in done.stdout.splitlines() if line.startswith("| `")]


def target_paths(rows: list[str]) -> list[str]:
    """Return the `File` cell of every mechanical row."""
    return [row.split("|")[1].strip().strip("`") for row in rows]


def owner_counts(paths: list[str]) -> dict[str, int]:
    """Count the modules that directly import each target, from the grimp graph."""
    graph = grimp.build_graph(*ROOT_PACKAGES, include_external_packages=False)
    counts: dict[str, int] = {}
    for path in paths:
        if not path.endswith(".py"):
            continue
        module = dotted(path)
        if module not in graph.modules:
            counts[path] = 0
        else:
            counts[path] = len(graph.find_modules_that_directly_import(module))
    return counts


def judgment(path: str, owners: int) -> str:
    """Return the Blast Radius value for one target row."""
    if path.startswith("tests/"):
        return "Low"
    if not path.startswith("scripts/"):
        return "High" if path in NON_GRAPH_HIGH else "Medium"
    if owners > 1:
        return "High"
    return "Medium" if owners == 1 else "Low"


def rewrite(plan: Path) -> tuple[list[str], int, int, list[str]]:
    """Return the plan lines, the table data-row range, and the rewritten rows."""
    lines = plan.read_text(encoding="utf-8").split("\n")
    rows = mechanical_rows(plan)
    bounds = None
    for index, line in enumerate(lines):
        if line == SECTION_HEADING:
            bounds = index
            break
    if bounds is None:
        print(f"refused: section not found: {SECTION_HEADING}", file=sys.stderr)
        raise SystemExit(1)
    first = bounds + 1
    while first < len(lines) and not lines[first].startswith("| `"):
        first += 1
    end = first
    while end < len(lines) and lines[end].startswith("| `"):
        end += 1
    owners = owner_counts(target_paths(rows))
    new_rows: list[str] = []
    for row in rows:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        path = cells[0].strip("`")
        cells[2] = judgment(path, owners.get(path, 0))
        new_rows.append("| " + " | ".join(cells) + " |")
    return lines, first, end, new_rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(
            "usage: fill_blast_radius.py <plan> [--apply] [--dry-run]", file=sys.stderr
        )
        return 2
    plan = Path(argv[0])
    try:
        lines, start, end, rows = rewrite(plan)
    except SystemExit as exc:
        return int(exc.code or 1)
    except OSError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    if "--dry-run" in argv:
        for old, new in zip(lines[start:end], rows):
            if old != new:
                print(f"- {old}\n+ {new}")
        return 0
    new_text = "\n".join(lines[:start] + rows + lines[end:])
    if "--apply" in argv:
        plan.write_text(new_text, encoding="utf-8")
    else:
        print(new_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
