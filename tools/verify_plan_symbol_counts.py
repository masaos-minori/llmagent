#!/usr/bin/env python
"""Adversarial verification helper: re-measure a Plan's symbol and test hit counts.

Re-runs the reproducible measures a Plan's inventory sections claim:
  1. `Symbol inventory` rows — the number of files in each root that contain the
      literal (`rg -l -F <symbol>`, per root), compared with the Plan's stated counts.
      A row that states a meaning split (`pinned` — homonyms) cannot be reproduced row
      by row against a whole-symbol measure, so it is reported as skipped; an aggregate
      count in its classification cell ("15 files under `scripts/agent/memory/`") is
      verified against the literal count in that directory.
  2. `Test classification` rows — the number of literal hits in each listed test file
      (`rg -o -F <symbol> | wc -l`, summed over the symbol set), compared with the
      Plan's stated count.

Also lists, per root, the measured files the Plan names neither by full path nor by
basename and that no aggregate count covers, so a homonym-only or omitted file is
visible instead of silently excluded. Read-only tool; run at
plan-to-implementation-procedure Step 3a.

Usage:
    uv run python tools/verify_plan_symbol_counts.py plans/<plan>.md [root ...]
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

DEFAULT_ROOTS = ["scripts", "tests", "docs"]
TEST_COUNT = re.compile(r"`(tests/[^`]+\.py)`(?: \((\d+)\))?")
AGGREGATE = re.compile(r"(\d+) files? under `([^`]+)`")
# A row states whole-symbol totals when its symbol cell is unqualified or is marked as
# the sum of the meaning rows below it.
COMPARABLE_QUALIFIER = "all meanings"

Row = tuple[str, list[str], list[str], str]  # label, symbols, claims, classification


def measured_files(symbol: str, path: str) -> list[str]:
    out = subprocess.run(
        ["rg", "-l", "-F", symbol, path], capture_output=True, text=True
    )
    return sorted(line for line in out.stdout.splitlines() if line)


def measured_hits(symbol: str, path: str) -> int:
    out = subprocess.run(
        ["rg", "-o", "-F", symbol, path], capture_output=True, text=True
    )
    return len([line for line in out.stdout.splitlines() if line])


def symbol_rows(text: str) -> list[Row]:
    """Return (label, symbols, per-root claim cells, classification) per inventory row."""
    section = text.split("### Symbol inventory", 1)
    if len(section) < 2:
        return []
    rows: list[Row] = []
    for line in section[1].splitlines():
        if line.startswith("### "):
            break
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.split("|")]
        label = cells[1].replace("`", "").strip()
        symbols = [
            part.strip().strip("`") for part in label.split(" — ")[0].split(" / ")
        ]
        rows.append((label, symbols, cells[2:5], cells[5] if len(cells) > 5 else ""))
    return rows


def comparable(label: str) -> bool:
    return " — " not in label or label.endswith(COMPARABLE_QUALIFIER)


def test_claims(text: str) -> list[tuple[str, int]]:
    return [(path, int(count)) for path, count in TEST_COUNT.findall(text) if count]


def aggregates(rows: list[Row]) -> list[tuple[str, str, int]]:
    """Aggregate count phrases as (symbol, directory, claimed file count)."""
    found: list[tuple[str, str, int]] = []
    for _, row_symbols, _, classification in rows:
        for claim, directory in AGGREGATE.findall(classification):
            found.append((row_symbols[0], directory.rstrip("/"), int(claim)))
    return found


def named_by_aggregate(path: str, agg_rows: list[tuple[str, str, int]]) -> bool:
    parent = Path(path).parent.as_posix()
    return any(
        directory == parent and measured_hits(symbol, path) > 0
        for symbol, directory, _ in agg_rows
    )


def unnamed_files(
    text: str,
    symbols: list[str],
    roots: list[str],
    agg_rows: list[tuple[str, str, int]],
) -> dict[str, list[str]]:
    """Measured files the Plan names neither by path nor by basename and no aggregate covers."""
    missing: dict[str, list[str]] = {}
    for root in roots:
        measured: set[str] = set()
        for symbol in symbols:
            measured.update(measured_files(symbol, root))
        missing[root] = sorted(
            path
            for path in measured
            if f"`{path}`" not in text
            and f"`{Path(path).name}`" not in text
            and not named_by_aggregate(path, agg_rows)
        )
    return missing


def main() -> int:
    plan = Path(sys.argv[1])
    roots = sys.argv[2:] or DEFAULT_ROOTS
    text = plan.read_text(encoding="utf-8")
    rows = symbol_rows(text)
    symbols = list(dict.fromkeys(symbol for row in rows for symbol in row[1]))

    findings = 0
    print(
        f"=== Symbol inventory ({len(symbols)} symbols, roots: {', '.join(roots)}) ==="
    )
    compared = 0
    skipped = 0
    for label, row_symbols, claims, _ in rows:
        measured = [
            sum(len(measured_files(symbol, root)) for symbol in row_symbols)
            for root in roots
        ]
        if comparable(label):
            compared += 1
            differs = [
                f"{root}={claim}->{actual}"
                for root, claim, actual in zip(roots, claims, measured)
                if claim.isdigit() and int(claim) != actual
            ]
            findings += len(differs)
            line = (
                " ".join(differs)
                if differs
                else " ".join(
                    f"{root}={actual}" for root, actual in zip(roots, measured)
                )
            )
            print(f"  {label}: {line}")
        else:
            skipped += 1
            print(f"  {label}: skipped (meaning split; row claims {', '.join(claims)})")
    print(f"compared rows: {compared}   skipped: {skipped}")

    agg_rows = aggregates(rows)
    print("\n=== Aggregate count phrases ===")
    for symbol, directory, claim in agg_rows:
        actual = len(measured_files(symbol, directory))
        if claim != actual:
            findings += 1
            print(f"  {symbol} under {directory}: plan={claim} measured={actual}")
        else:
            print(
                f"  {symbol} under {directory}: plan={claim} measured={actual} (match)"
            )
    print(f"aggregate phrases: {len(agg_rows)}")

    print("\n=== Test classification hit counts ===")
    test_rows = test_claims(text)
    for path, claim in test_rows:
        actual = sum(measured_hits(symbol, path) for symbol in symbols)
        if actual != claim:
            findings += 1
            print(f"  {path}: plan={claim} measured={actual}")
        else:
            print(f"  {path}: plan={claim} measured={actual} (match)")
    print(f"listed test files with counts: {len(test_rows)}")

    print("\n=== Measured files the Plan does not name, by root ===")
    for root, paths in unnamed_files(text, symbols, roots, agg_rows).items():
        findings += len(paths)
        print(f"{root}: not named={len(paths)}")
        for path in paths:
            hits = {
                s: measured_hits(s, path) for s in symbols if measured_hits(s, path)
            }
            print(f"  {path}: {dict(sorted(hits.items()))}")

    print(f"\nfindings: {findings}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
