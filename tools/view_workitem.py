#!/usr/bin/env python3
"""tools/view_workitem.py - Read-only viewer for issues, plans, and implementation procedures.

Reads work item files and prints a list of them or one named section, so a workflow step
can ask for the one fact it needs instead of reading a whole file or searching by hand.
It never writes a file and never runs `git`.

Usage:
    python tools/view_workitem.py list [--kind {issue,plan,implementation-procedure}]...
        [--dir {open,done,all}] [--prefix YYYYMMDD[-HHMMSS]] [--since YYYYMMDD]
        [--target PATH] [--source-issue PATH] [--format {text,json}] [--root DIR]
    python tools/view_workitem.py show PATH --section NAME [--format {text,json}]
        [--root DIR]

`list` reports, per work item: path, kind, directory (`open` or `done`), title, priority,
status (a plan's or procedure's Execution Status values), summary, target paths, and for a
plan its `Source issue` and `Freeze status`. A field an older work item lacks is empty,
never an error. `--target` keeps items whose target paths contain PATH as a substring;
`--source-issue` keeps plans whose Traceability `Source issue` equals PATH.

`show` prints the body of the section whose title is NAME (case-insensitive; a `## `
section first, then `### `). The JSON form adds the section's table, when it has one.

Exit codes: 0 success; 1 a file or directory is missing; 2 usage error; 3 the section is
not found.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import (
    cell_path,
    parse_table,
    section_bounds,
    section_text,
    target_rows,
)
from tools._workitem_status_table import parse_execution_status_rows

ROOT_DIR = Path(__file__).resolve().parent.parent

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_USAGE = 2
EXIT_NO_SECTION = 3

KIND_DIRS = {
    "issue": "issues",
    "plan": "plans",
    "implementation-procedure": "implementations",
}
_DIR_KINDS = {directory: kind for kind, directory in KIND_DIRS.items()}

_SOURCE_ISSUE_RE = re.compile(r"^- \*\*Source issue\*\*:\s*(.+?)\s*$", re.MULTILINE)
_FREEZE_RE = re.compile(r"^\*\*Freeze status\*\*:\s*(\S+)", re.MULTILINE)
_TITLE_WINDOW = 8
_SUMMARY_LIMIT = 160


@dataclass(frozen=True)
class Item:
    """The facts `list` reports for one work item."""

    path: str
    kind: str
    directory: str
    title: str
    priority: str
    status: str
    summary: str
    targets: tuple[str, ...]
    source_issue: str
    freeze: str


def _first_line(text: str | None, limit: int | None = None) -> str:
    """The first non-empty line of a section body, without list markers or emphasis."""
    for raw in (text or "").splitlines():
        line = raw.strip().lstrip("-*").strip().strip("*").strip()
        if line:
            return line[:limit] if limit else line
    return ""


def _title(lines: list[str]) -> str:
    for line in lines[:_TITLE_WINDOW]:
        if line.startswith("# "):
            return line[2:].strip()
    return _first_line(section_text(lines, "## Goal"), _SUMMARY_LIMIT)


def _status(text: str) -> str:
    rows = parse_execution_status_rows(text)
    if rows is None:
        return ""
    values = {row.get("Status", "").strip() for row in rows}
    return "; ".join(sorted(value for value in values if value))


def _bullet_paths(body: str | None) -> list[str]:
    paths: list[str] = []
    for raw in (body or "").splitlines():
        line = raw.strip()
        if not line.startswith(("-", "*")):
            continue
        path = cell_path(line.lstrip("-*").strip()).rstrip(",.;:")
        if "/" in path or "." in path:
            paths.append(path)
    return paths


def _targets(kind: str, lines: list[str]) -> list[str]:
    if kind == "plan":
        return [row.path for row in target_rows(lines)]
    if kind == "issue":
        return _bullet_paths(section_text(lines, "## Target Files or Areas"))
    found = _bullet_paths(section_text(lines, "### Target file")) or [
        cell_path(_first_line(section_text(lines, "### Target file")))
    ]
    found += _bullet_paths(section_text(lines, "### Companion test files"))
    return [path for path in found if path]


def read_item(root: Path, path: Path, kind: str, directory: str) -> Item:
    """Parse one work item file into an `Item` (missing fields are empty)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    source = _SOURCE_ISSUE_RE.search(section_text(lines, "## Traceability") or "")
    freeze = _FREEZE_RE.search(text) if kind == "plan" else None
    return Item(
        path=path.relative_to(root).as_posix(),
        kind=kind,
        directory=directory,
        title=_title(lines),
        priority=_first_line(section_text(lines, "## Priority")),
        status=_status(text) if kind != "issue" else "",
        summary=_first_line(
            section_text(lines, "## Summary") or section_text(lines, "## Goal"),
            _SUMMARY_LIMIT,
        ),
        targets=tuple(_targets(kind, lines)),
        source_issue=source.group(1).strip("`") if source else "",
        freeze=freeze.group(1) if freeze else "",
    )


def collect(root: Path, kinds: list[str], directories: list[str]) -> list[Item]:
    """Every work item of the given kinds in the given directories, sorted by path."""
    items: list[Item] = []
    for kind in kinds:
        base = root / KIND_DIRS[kind]
        for directory in directories:
            folder = base if directory == "open" else base / "done"
            for path in sorted(folder.glob("*.md")):
                items.append(read_item(root, path, kind, directory))
    return sorted(items, key=lambda item: item.path)


def _keep(item: Item, args: argparse.Namespace) -> bool:
    name = Path(item.path).name
    if args.prefix and not name.startswith(args.prefix):
        return False
    if args.since and name[:8] < args.since:
        return False
    if args.target and not any(args.target in target for target in item.targets):
        return False
    return not (args.source_issue and item.source_issue != args.source_issue)


def _item_line(item: Item) -> str:
    label = (
        (item.priority if item.kind == "issue" else item.status) or item.priority or "-"
    )
    return f"{item.path}  [{item.kind}/{item.directory}]  {label}  {item.title}"


def cmd_list(args: argparse.Namespace) -> int:
    kinds = args.kind or list(KIND_DIRS)
    directories = ["open", "done"] if args.dir == "all" else [args.dir]
    root = Path(args.root)
    if not root.is_dir():
        print(f"ERROR: root not found: {root}", file=sys.stderr)
        return EXIT_MISSING
    items = [item for item in collect(root, kinds, directories) if _keep(item, args)]
    if args.format == "json":
        payload = [{**asdict(item), "targets": list(item.targets)} for item in items]
        sys.stdout.write(orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode())
        sys.stdout.write("\n")
    else:
        for item in items:
            print(_item_line(item))
    return EXIT_OK


def _find_section(lines: list[str], name: str) -> tuple[int, int] | None:
    for marks in ("##", "###", "####"):
        bounds = section_bounds(lines, f"{marks} {name}", ignore_case=True)
        if bounds is not None:
            return bounds
    return None


def cmd_show(args: argparse.Namespace) -> int:
    root = Path(args.root)
    path = Path(args.path)
    path = path if path.is_absolute() else root / path
    if not path.is_file():
        print(f"ERROR: file not found: {args.path}", file=sys.stderr)
        return EXIT_MISSING
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        print(f"ERROR: not under the root: {args.path}", file=sys.stderr)
        return EXIT_USAGE
    if relative.parts[0] not in _DIR_KINDS:
        print(f"ERROR: not a work item path: {args.path}", file=sys.stderr)
        return EXIT_USAGE
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    bounds = _find_section(lines, args.section)
    if bounds is None:
        print(f"ERROR: section not found: {args.section}", file=sys.stderr)
        return EXIT_NO_SECTION
    start, end = bounds
    body = "\n".join(lines[start + 1 : end]).strip("\n")
    if args.format == "text":
        print(body)
        return EXIT_OK
    table = parse_table(lines, start + 1, end, mismatch="keep", contiguous=False)
    payload = {
        "path": relative.as_posix(),
        "kind": _DIR_KINDS[relative.parts[0]],
        "section": lines[start].strip(),
        "text": body,
        "table": None
        if table is None
        else {
            "header": list(table.header),
            "rows": [list(row.cells) for row in table.rows],
        },
    }
    sys.stdout.write(orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode())
    sys.stdout.write("\n")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only work item viewer.")
    sub = parser.add_subparsers(dest="command", required=True)
    list_parser = sub.add_parser("list", help="List work items with their key facts")
    list_parser.add_argument(
        "--kind", action="append", choices=sorted(KIND_DIRS), help="Repeatable"
    )
    list_parser.add_argument("--dir", choices=("open", "done", "all"), default="open")
    list_parser.add_argument("--prefix", help="Keep files whose name starts with this")
    list_parser.add_argument("--since", help="Keep files dated YYYYMMDD or later")
    list_parser.add_argument(
        "--target", help="Keep items targeting a path containing it"
    )
    list_parser.add_argument("--source-issue", help="Keep plans filed from this issue")
    show_parser = sub.add_parser("show", help="Print one named section of a work item")
    show_parser.add_argument("path")
    show_parser.add_argument("--section", required=True)
    for each in (list_parser, show_parser):
        each.add_argument("--format", choices=("text", "json"), default="text")
        each.add_argument("--root", default=str(ROOT_DIR), help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return cmd_list(args) if args.command == "list" else cmd_show(args)


if __name__ == "__main__":
    sys.exit(main())
