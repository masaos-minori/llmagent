#!/usr/bin/env python
"""Adversarial verification helper: print cited source lines from a Plan or Issue.

Extracts `path:LINE` and `path:LINE-LINE` citations from a Plan or Issue document and
prints the corresponding lines from the current repository state so each claim
can be compared against the source. Read-only tool; run at
plan-to-implementation-procedure Step 3a.

Cited paths resolve against the repository root (`--root`), the state the Plan
describes.

Usage:
    uv run python tools/check_plan_citations.py <plan-or-issue>.md [--root DIR]
    uv run python tools/check_plan_citations.py <plan-or-issue>.md --drift [--near N]

Exit codes: 0 pass, 1 findings (missing file, start line past EOF, or range end
past EOF), 2 usage or environment error.

`--drift` replaces the source listing with one status line per distinct citation that has a
backticked symbol in its context (the table cell holding it, else its line): `at` (a symbol
occurs inside the cited range), `near` (the closest occurrence is within `--near` lines, default
25, printed as `offset=+N` or `-N` from the nearer range edge), `far` (beyond the window),
`absent` (no occurrence in the file), or `unchecked` (no symbol in the context; not drift).
A citation takes the best result among the symbols of its context (`at`, `near`, `far`,
`absent`) and the line names the symbol that decided; a cell citing several locations of one file
with different symbols can therefore hide a drift behind a matching symbol. A missing file or an
out-of-range citation prints the default mode's line and counts as a finding. A final `summary`
line gives the counts. Exit 1 when any citation is `near`, `far`, or `absent` or a finding
exists, 0 otherwise, 2 for a usage or environment error (`--near` without `--drift` is one).
The default mode prints and exits exactly as before.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import EXIT_FINDINGS, REPO_ROOT

CITE = re.compile(
    r"`([A-Za-z0-9_./-]+\.(?:py|json|toml|md|yaml|sql|sh|yml|txt)):(\d+)(?:-(\d+))?`"
)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Print the source lines a Plan cites, for claim comparison."
    )
    parser.add_argument("plan", type=Path, help="plan document")
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="repository root cited paths resolve against",
    )
    parser.add_argument(
        "--drift",
        action="store_true",
        help="report whether each cited symbol is still inside the cited range",
    )
    parser.add_argument(
        "--near",
        type=int,
        default=None,
        help="window in lines for `near` (default 25; requires --drift)",
    )
    return parser


DEFAULT_NEAR = 25
_RANK = {"at": 0, "near": 1, "far": 2, "absent": 3}
_EXTENSIONS = frozenset({"py", "json", "toml", "md", "yaml", "sql", "sh", "yml", "txt"})
_IGNORED_NAMES = frozenset({"None", "True", "False", "self", "cls", "N"})
_BACKTICKED = re.compile(r"`([^`]+)`")
_SYMBOL = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*(\(\))?$")
_CELL_SPLIT = re.compile(r"(?<!\\)\|")


@dataclass(frozen=True)
class Verdict:
    """The classification of one citation: status, deciding symbol, signed offset."""

    status: str
    symbol: str | None = None
    offset: int | None = None


def _context(text: str, start: int) -> str:
    """The table cell holding the citation at `start`, else its whole line."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    line = text[line_start : len(text) if line_end == -1 else line_end]
    if not line.lstrip().startswith("|"):
        return line
    position = line_start
    for cell in _CELL_SPLIT.split(line):
        if position <= start <= position + len(cell):
            return cell
        position += len(cell) + 1
    return line


def _symbols(context: str) -> list[str]:
    """Backticked names of the context that can be searched for in a source file."""
    found: list[str] = []
    for token in _BACKTICKED.findall(context):
        if "/" in token or not _SYMBOL.match(token):
            continue
        name = token[:-2] if token.endswith("()") else token
        last = name.rsplit(".", 1)[-1]
        if last in _EXTENSIONS or last in _IGNORED_NAMES or len(last) < 3:
            continue
        if last not in found:
            found.append(last)
    return found


def _occurrences(lines: list[str], symbol: str) -> list[int]:
    """1-indexed lines where `symbol` occurs as a whole word."""
    pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(symbol)}(?![A-Za-z0-9_])")
    return [number for number, line in enumerate(lines, 1) if pattern.search(line)]


def _classify_symbol(
    lines: list[str], first: int, last: int, symbol: str, near: int
) -> Verdict:
    hits = _occurrences(lines, symbol)
    if any(first <= number <= last for number in hits):
        return Verdict("at", symbol)
    if not hits:
        return Verdict("absent", symbol)
    offsets = [number - first if number < first else number - last for number in hits]
    offset = min(offsets, key=abs)
    return Verdict("near" if abs(offset) <= near else "far", symbol, offset)


def _classify(
    lines: list[str], first: int, last: int, symbols: list[str], near: int
) -> Verdict:
    """The best verdict among the symbols (`at` over `near` over `far` over `absent`)."""
    if not symbols:
        return Verdict("unchecked")
    verdicts = [_classify_symbol(lines, first, last, name, near) for name in symbols]
    return min(verdicts, key=lambda v: (_RANK[v.status], abs(v.offset or 0)))


def _format(path: str, first: int, last: int, verdict: Verdict) -> str:
    line = f"{verdict.status} {path}:{first}-{last}"
    if verdict.symbol is not None:
        line += f" symbol={verdict.symbol}"
    if verdict.status in ("near", "far"):
        line += f" offset={verdict.offset:+d}"
    return line


def _citation_problem(
    lines: list[str] | None, path: str, first: int, last: int
) -> str | None:
    """The default mode's finding line for this citation, or `None` when it is in range."""
    if lines is None:
        return f"MISSING FILE: {path}"
    if first > len(lines):
        return f"OUT OF RANGE: {path}:{first} (file has {len(lines)} lines)"
    if last > len(lines):
        return f"PAST END: {path}:{first}-{last} (file has {len(lines)} lines)"
    return None


def _drift_report(text: str, root: Path, near: int) -> int:
    """Print one status line per distinct citation and a summary; 1 on drift or findings."""
    seen: set[tuple[str, str, tuple[str, ...]]] = set()
    counts = {"at": 0, "near": 0, "far": 0, "absent": 0, "unchecked": 0}
    findings = 0
    for match in CITE.finditer(text):
        path, first = match.group(1), int(match.group(2))
        last = int(match.group(3)) if match.group(3) else first
        symbols = _symbols(_context(text, match.start()))
        key = (path, match.group(0), tuple(symbols))
        if key in seen:
            continue
        seen.add(key)
        source = root / path
        lines: list[str] | None = None
        if source.is_file():
            try:
                lines = source.read_text(encoding="utf-8").splitlines()
            except OSError as exc:
                print(f"ERROR: {path}: {exc}", file=sys.stderr)
                return 2
        problem = _citation_problem(lines, path, first, last)
        if problem is not None or lines is None:
            print(problem)
            findings += 1
            continue
        verdict = _classify(lines, first, last, symbols, near)
        counts[verdict.status] += 1
        print(_format(path, first, last, verdict))
    total = sum(counts.values())
    print(
        f"summary: {total} citations, at {counts['at']}, near {counts['near']}, "
        f"far {counts['far']}, absent {counts['absent']}, unchecked {counts['unchecked']}"
    )
    drifted = counts["near"] + counts["far"] + counts["absent"]
    return EXIT_FINDINGS if drifted or findings else 0


def _print_citations(text: str, root: Path) -> int:
    """The default mode: print each distinct citation's lines; 1 on findings, 2 on read errors."""
    seen: set[tuple[str, str]] = set()
    findings = 0
    for match in CITE.finditer(text):
        path, start, end = match.group(1), int(match.group(2)), match.group(3)
        key = (path, match.group(0))
        if key in seen:
            continue
        seen.add(key)
        src = root / path
        if not src.is_file():
            print(f"MISSING FILE: {path}")
            findings += 1
            continue
        try:
            lines = src.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            print(f"ERROR: {path}: {exc}", file=sys.stderr)
            return 2
        if start > len(lines):
            print(f"OUT OF RANGE: {path}:{start} (file has {len(lines)} lines)")
            findings += 1
            continue
        requested_end = int(end) if end else start
        if requested_end > len(lines):
            print(
                f"PAST END: {path}:{start}-{requested_end} "
                f"(file has {len(lines)} lines)"
            )
            findings += 1
            continue
        stop = requested_end
        print(f"--- {path}:{start}-{stop} ({len(lines)} lines total)")
        for n in range(start, stop + 1):
            print(f"  {n}: {lines[n - 1]}")
    return EXIT_FINDINGS if findings else 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.near is not None and not args.drift:
        parser.error("--near requires --drift")
    try:
        text = args.plan.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: plan file {args.plan}: {exc}", file=sys.stderr)
        return 2
    if args.drift:
        return _drift_report(
            text, args.root, DEFAULT_NEAR if args.near is None else args.near
        )
    return _print_citations(text, args.root)


if __name__ == "__main__":
    sys.exit(main())
