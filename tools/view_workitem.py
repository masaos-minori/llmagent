#!/usr/bin/env python3
"""tools/view_workitem.py - Read-only viewer for issues, plans, and implementation procedures.

Reads work item files and prints a list of them or one named section, so a workflow step
can ask for the one fact it needs instead of reading a whole file or searching by hand.
It never writes a file and never runs `git`.

Usage:
    python tools/view_workitem.py list [--kind {issue,plan,implementation-procedure}]...
        [--dir {open,done,all}] [--prefix YYYYMMDD[-HHMMSS]] [--since YYYYMMDD]
        [--target PATH] [--source-issue PATH] [--grep REGEX] [--format {text,json}]
        [--root DIR]
    python tools/view_workitem.py trace PATH [--format {text,json}] [--root DIR]
    python tools/view_workitem.py show PATH --section NAME [--format {text,json}]
        [--root DIR]

`list` reports, per work item: path, kind, directory (`open` or `done`), title, priority,
status (a plan's or procedure's Execution Status values), summary, target paths, its
`Source issue` and `Source plan` (a procedure's Plan), and for a plan its `Freeze status`. A field an older work item lacks is empty,
never an error. `--target` keeps items whose target paths contain PATH as a substring;
`--source-issue` keeps plans whose Traceability `Source issue` equals PATH.

`--grep REGEX` keeps items whose file text matches the case-insensitive regular expression
(after the other filters) and reports the first matching lines (`MAX_MATCHES`) with their
line numbers; the JSON form adds a `matches` list per item.

`trace PATH` prints the lineage of one work item, open or `done/` (the name is matched, not
the directory): its ancestors (Plan, issue), then the item, then its descendants (Plans
filed from an issue, procedures written for a Plan), with every directory searched. A
parent that is empty or names nothing known is reported as `unknown`; nothing is inferred
from file names. The JSON form gives `ancestors`, `descendants` (nested `children`), and
`unresolved`.

`show` prints the body of the section whose title is NAME (case-insensitive; a `## `
section first, then `### `). The JSON form adds the section's table, when it has one.

Exit codes: 0 success; 1 a file or directory is missing (for `trace`, the work item is not
found); 2 usage error (including an invalid `--grep` regex); 3 the section is not found.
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

from tools._workitem_fields import freeze_status, source_issue, source_plan
from tools._workitem_markdown import (
    cell_path,
    parse_table,
    section_bounds,
    section_text,
    target_rows,
)
from tools._workitem_status_table import status_summary
from tools._workitem_trace import Lineage, Tree, build_lineage, find_item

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

_TITLE_WINDOW = 8
_SUMMARY_LIMIT = 160
MAX_MATCHES = 3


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
    source_plan: str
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
    trace = section_text(lines, "## Traceability") or ""
    source = source_issue(trace)
    freeze = freeze_status(text) if kind == "plan" else None
    return Item(
        path=path.relative_to(root).as_posix(),
        kind=kind,
        directory=directory,
        title=_title(lines),
        priority=_first_line(section_text(lines, "## Priority")),
        status=(status_summary(text) or "") if kind != "issue" else "",
        summary=_first_line(
            section_text(lines, "## Summary") or section_text(lines, "## Goal"),
            _SUMMARY_LIMIT,
        ),
        targets=tuple(_targets(kind, lines)),
        source_issue=source or "",
        source_plan=source_plan(trace) or "",
        freeze=freeze or "",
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


def _grep_matches(root: Path, item: Item, pattern: re.Pattern[str]) -> list[dict]:
    """The first `MAX_MATCHES` lines of the item's file that match, with line numbers."""
    text = (root / item.path).read_text(encoding="utf-8", errors="replace")
    found = [
        {"line": number, "text": line.strip()[:_SUMMARY_LIMIT]}
        for number, line in enumerate(text.splitlines(), start=1)
        if pattern.search(line)
    ]
    return found[:MAX_MATCHES] if found else []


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
    pattern = None
    if args.grep:
        try:
            pattern = re.compile(args.grep, re.IGNORECASE)
        except re.error as exc:
            print(f"ERROR: invalid --grep regex: {exc}", file=sys.stderr)
            return EXIT_USAGE
    items = [item for item in collect(root, kinds, directories) if _keep(item, args)]
    hits: dict[str, list[dict]] = {}
    if pattern is not None:
        for item in items:
            if found := _grep_matches(root, item, pattern):
                hits[item.path] = found
        items = [item for item in items if item.path in hits]
    if args.format == "json":
        payload = [{**asdict(item), "targets": list(item.targets)} for item in items]
        if pattern is not None:
            for entry in payload:
                entry["matches"] = hits[entry["path"]]
        sys.stdout.write(orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode())
        sys.stdout.write("\n")
    else:
        for item in items:
            print(_item_line(item))
            for match in hits.get(item.path, []):
                print(f"    L{match['line']}: {match['text']}")
    return EXIT_OK


def _node(item: Item) -> dict:
    return {**asdict(item), "targets": list(item.targets)}


def _tree_json(nodes: Tree[Item]) -> list[dict]:
    return [{**_node(item), "children": _tree_json(kids)} for item, kids in nodes]


def _tree_lines(nodes: Tree[Item], depth: int) -> list[str]:
    lines: list[str] = []
    for item, kids in nodes:
        lines.append("  " * depth + _item_line(item))
        lines.extend(_tree_lines(kids, depth + 1))
    return lines


def _render_lineage(lineage: Lineage[Item], fmt: str) -> str:
    if fmt == "json":
        payload = {
            "target": _node(lineage.target),
            "ancestors": [_node(item) for item in lineage.ancestors],
            "descendants": _tree_json(lineage.tree),
            "unresolved": lineage.unresolved,
        }
        return orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode() + "\n"
    lines: list[str] = []
    if lineage.unresolved:
        lines.append(f"(parent unknown: {lineage.unresolved})")
    for depth, item in enumerate(lineage.ancestors):
        lines.append("  " * depth + _item_line(item))
    depth = len(lineage.ancestors)
    lines.append("  " * depth + _item_line(lineage.target) + "  <== target")
    lines.extend(_tree_lines(lineage.tree, depth + 1))
    return "\n".join(lines) + "\n"


def cmd_trace(args: argparse.Namespace) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"ERROR: root not found: {root}", file=sys.stderr)
        return EXIT_MISSING
    items = collect(root, list(KIND_DIRS), ["open", "done"])
    target = find_item(items, args.path)
    if target is None:
        print(f"ERROR: work item not found: {args.path}", file=sys.stderr)
        return EXIT_MISSING
    sys.stdout.write(_render_lineage(build_lineage(items, target), args.format))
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
    list_parser.add_argument(
        "--grep", help="Keep items whose text matches this regex (case-insensitive)"
    )
    trace_parser = sub.add_parser(
        "trace", help="Print the issue -> plan -> procedure lineage of one work item"
    )
    trace_parser.add_argument("path")
    show_parser = sub.add_parser("show", help="Print one named section of a work item")
    show_parser.add_argument("path")
    show_parser.add_argument("--section", required=True)
    for each in (list_parser, show_parser, trace_parser):
        each.add_argument("--format", choices=("text", "json"), default="text")
        each.add_argument("--root", default=str(ROOT_DIR), help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"list": cmd_list, "show": cmd_show, "trace": cmd_trace}
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
