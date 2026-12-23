#!/usr/bin/env python3
"""tools/view_workitem.py - Read-only viewer for issues, plans, and implementation procedures.

Reads work item files and prints a list of them or one named section, so a workflow step
can ask for the one fact it needs instead of reading a whole file or searching by hand.
It never writes a file and never runs `git`.

Usage:
    python tools/view_workitem.py list [--kind {issue,plan,implementation-procedure}]...
        [--dir {open,done,all}] [--prefix YYYYMMDD[-HHMMSS]] [--since YYYYMMDD]
        [--target PATH] [--source-issue PATH] [--grep REGEX] [--status TEXT]
        [--priority VALUE] [--by-unit] [--format {text,json}] [--root DIR]
    python tools/view_workitem.py trace PATH [--format {text,json}] [--root DIR]
    python tools/view_workitem.py order PLAN [--rows] [--work-list PATH ...]
        [--format {text,json}] [--root DIR]
    python tools/view_workitem.py show PATH [PATH ...] --section NAME
        [--section NAME ...] [--format {text,json}] [--root DIR]

`list` reports, per work item: path, kind, directory (`open` or `done`), title, priority,
status (a plan's or procedure's Execution Status values), summary, target paths, its
`Source issue` and `Source plan` (a procedure's Plan), and for a plan its `Freeze status`. A field an older work item lacks is empty,
never an error. `--target` keeps items whose target paths contain PATH as a substring;
`--source-issue` keeps plans whose Traceability `Source issue` equals PATH.

`--status TEXT` keeps items whose status summary contains TEXT (items with no status
are dropped, so issues never match); `--priority VALUE` keeps items whose `## Priority`
first line equals VALUE ignoring case (a procedure has none and is dropped). `--by-unit`
groups the text output of procedures that declare a release unit under `Unit: NAME
(PLAN)` lines; the JSON form always carries `release_unit` (empty when none).

`--grep REGEX` keeps items whose file text matches the case-insensitive regular expression
(after the other filters) and reports the first matching lines (`MAX_MATCHES`) with their
line numbers; the JSON form adds a `matches` list per item.

`trace PATH` prints the lineage of one work item, open or `done/` (the name is matched, not
the directory): its ancestors (Plan, issue), then the item, then its descendants (Plans
filed from an issue, procedures written for a Plan), with every directory searched. A
parent that is empty or names nothing known is reported as `unknown`; nothing is inferred
from file names. The JSON form gives `ancestors`, `descendants` (nested `children`), and
`unresolved`.

`order PLAN` lists the procedures whose `Source plan` is PLAN (found under `plans/` or
`plans/done/`) in Plan phase order: `Phase N` groups, `[gated]` for a procedure whose
Execution Status carries a `Gated:` note, a stderr warning for a procedure no Plan step
cites. Procedures are read from the open `implementations/` directory. `--rows` adds, per
target row of the Plan, the covering document (`companion of row N` for a companion test,
`uncovered` otherwise) and `--work-list PATH ...` adds an `order:` line for each listed pair
that is out of the Plan's row order (informational; the exit code stays 0); either option
also reads `implementations/done/`.

`show` prints the body of the section whose title is NAME (case-insensitive; a `## `
section first, then `### `). The JSON form adds the section's table, when it has one.
With several paths or several `--section` options every requested section is printed
behind a `== PATH :: SECTION` line (JSON: a list), each missing file or section is
reported on stderr, and the rest still print. Printing the `Execution Status` section of
a procedure that declares a release unit adds a `Release unit: NAME` line.

Exit codes: 0 success; 1 a file or directory is missing (for `trace`, the work item is not
found; for `order`, the Plan); 2 usage error (including an invalid `--grep` regex); 3 the
section is not found. With several paths or sections the worst applies: 2, then 1, then 3.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_fields import (
    freeze_status,
    related_target_files,
    release_unit,
    source_issue,
    source_plan,
)
from tools._workitem_index_cache import (
    cache_file,
    load_entries,
    save_entries,
    scan_items,
    schema_key,
)
from tools._workitem_markdown import (
    cell_path,
    parse_table,
    section_bounds,
    section_text,
    target_rows,
)
from tools._workitem_plan_order import (
    NO_PHASE,
    OrderedProcedure,
    normalize_plan_path,
    order_procedures,
    procedure_is_gated,
    resolve_plan_file,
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
    release_unit: str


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


def _unit_of(kind: str, text: str) -> str:
    """The release unit a procedure declares, empty for other kinds or none."""
    if kind != "implementation-procedure":
        return ""
    return release_unit(text) or ""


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
        release_unit=_unit_of(kind, text),
    )


_PARSER_FILES = tuple(
    Path(__file__).resolve().parent / name
    for name in (
        "view_workitem.py",
        "_workitem_markdown.py",
        "_workitem_fields.py",
        "_workitem_status_table.py",
    )
)


def _item_from_dict(raw: dict[str, Any]) -> Item | None:
    try:
        return Item(**{**raw, "targets": tuple(raw["targets"])})
    except (KeyError, TypeError):
        return None


def collect(
    root: Path, kinds: list[str], directories: list[str], *, use_cache: bool = True
) -> list[Item]:
    """Every work item of the given kinds in the given directories, sorted by path.

    With `use_cache` a file whose path, mtime, and size match its cache entry is not
    parsed again; the cache is rewritten only when an entry changed or vanished.
    """
    schema = schema_key([each.name for each in fields(Item)], _PARSER_FILES)
    path = cache_file(root)
    cached = load_entries(path, schema) if use_cache else {}
    folders = [
        (
            root / KIND_DIRS[kind] / ("" if directory == "open" else "done"),
            kind,
            directory,
        )
        for kind in kinds
        for directory in directories
    ]
    items, updated = scan_items(
        root,
        folders,
        cached,
        lambda file, kind, directory: read_item(root, file, kind, directory),
        _node,
        _item_from_dict,
    )
    if use_cache and updated is not None:
        save_entries(path, schema, updated)
    return sorted(items, key=lambda item: item.path)


def _state_matches(item: Item, args: argparse.Namespace) -> bool:
    """The `--status` and `--priority` filters; an item without the field is dropped."""
    if args.status and not (item.status and args.status in item.status):
        return False
    return not (args.priority and item.priority.lower() != args.priority.lower())


def _keep(item: Item, args: argparse.Namespace) -> bool:
    name = Path(item.path).name
    if args.prefix and not name.startswith(args.prefix):
        return False
    if args.since and name[:8] < args.since:
        return False
    if args.target and not any(args.target in target for target in item.targets):
        return False
    if not _state_matches(item, args):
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
    items = collect(root, kinds, directories, use_cache=not args.no_cache)
    items = [item for item in items if _keep(item, args)]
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
        _print_items(items, hits, args.by_unit)
    return EXIT_OK


def _print_items(items: list[Item], hits: dict[str, list[dict]], by_unit: bool) -> None:
    """Print `list` text output; `by_unit` groups procedures under `Unit:` lines."""
    groups: dict[tuple[str, str], list[Item]] = {}
    for item in items:
        if by_unit and item.release_unit:
            plan = normalize_plan_path(item.source_plan) if item.source_plan else "N/A"
            groups.setdefault((plan, item.release_unit), []).append(item)
            continue
        _print_item(item, hits, "")
    for (plan, unit), members in sorted(groups.items()):
        print(f"Unit: {unit} ({plan})")
        for item in members:
            _print_item(item, hits, "  ")


def _print_item(item: Item, hits: dict[str, list[dict]], indent: str) -> None:
    print(indent + _item_line(item))
    for match in hits.get(item.path, []):
        print(f"{indent}    L{match['line']}: {match['text']}")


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
    items = collect(
        root, list(KIND_DIRS), ["open", "done"], use_cache=not args.no_cache
    )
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


def _open_item(root: Path, path_arg: str) -> tuple[Path, list[str]] | int:
    """The work item's path relative to `root` and its lines, or an exit code."""
    path = Path(path_arg)
    path = path if path.is_absolute() else root / path
    if not path.is_file():
        print(f"ERROR: file not found: {path_arg}", file=sys.stderr)
        return EXIT_MISSING
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        print(f"ERROR: not under the root: {path_arg}", file=sys.stderr)
        return EXIT_USAGE
    if relative.parts[0] not in _DIR_KINDS:
        print(f"ERROR: not a work item path: {path_arg}", file=sys.stderr)
        return EXIT_USAGE
    return relative, path.read_text(encoding="utf-8", errors="replace").splitlines()


def _section_payload(relative: Path, lines: list[str], bounds: tuple[int, int]) -> dict:
    start, end = bounds
    table = parse_table(lines, start + 1, end, mismatch="keep", contiguous=False)
    return {
        "path": relative.as_posix(),
        "kind": _DIR_KINDS[relative.parts[0]],
        "section": lines[start].strip(),
        "text": "\n".join(lines[start + 1 : end]).strip("\n"),
        "table": None
        if table is None
        else {
            "header": list(table.header),
            "rows": [list(row.cells) for row in table.rows],
        },
    }


def _unit_of_status_section(relative: Path, lines: list[str], name: str) -> str:
    """The release unit to report with an `Execution Status` section, else empty."""
    if name.strip().lower() != "execution status":
        return ""
    if _DIR_KINDS[relative.parts[0]] != "implementation-procedure":
        return ""
    return release_unit("\n".join(lines)) or ""


def _show_sections(
    relative: Path, lines: list[str], args: argparse.Namespace, payloads: list[dict]
) -> set[int]:
    """Print or collect the requested sections of one file; the exit codes hit."""
    many = len(args.paths) > 1 or len(args.sections) > 1
    codes: set[int] = set()
    for name in args.sections:
        bounds = _find_section(lines, name)
        if bounds is None:
            print(f"ERROR: section not found: {name}", file=sys.stderr)
            codes.add(EXIT_NO_SECTION)
            continue
        payload = _section_payload(relative, lines, bounds)
        unit = _unit_of_status_section(relative, lines, name)
        if args.format == "json":
            payloads.append({**payload, "release_unit": unit} if unit else payload)
            continue
        if many:
            print(f"== {payload['path']} :: {name}")
        print(payload["text"])
        if unit:
            print(f"Release unit: {unit}")
    return codes


def cmd_show(args: argparse.Namespace) -> int:
    root = Path(args.root)
    codes: set[int] = set()
    payloads: list[dict] = []
    for path_arg in args.paths:
        opened = _open_item(root, path_arg)
        if isinstance(opened, int):
            codes.add(opened)
            continue
        codes |= _show_sections(*opened, args, payloads)
    if payloads:
        many = len(args.paths) > 1 or len(args.sections) > 1
        body = payloads if many else payloads[0]
        sys.stdout.write(orjson.dumps(body, option=orjson.OPT_INDENT_2).decode())
        sys.stdout.write("\n")
    return next(
        (code for code in (EXIT_USAGE, EXIT_MISSING, EXIT_NO_SECTION) if code in codes),
        EXIT_OK,
    )


def _phase_label(phase: int | float) -> int | str:
    return "unmatched" if phase == NO_PHASE else int(phase)


def _order_phases(
    entries: list[OrderedProcedure], root: Path
) -> list[tuple[int | str, list[dict]]]:
    """Group ordered procedures by phase; warn on stderr for an uncited one."""
    phases: list[tuple[int | str, list[dict]]] = []
    for entry in entries:
        label = _phase_label(entry.phase)
        if not phases or phases[-1][0] != label:
            phases.append((label, []))
        relative = entry.path.relative_to(root).as_posix()
        phases[-1][1].append(
            {
                "path": relative,
                "status": status_summary(entry.content) or "no status",
                "gated": procedure_is_gated(entry.content),
            }
        )
        if entry.phase == NO_PHASE:
            print(f"WARNING: no Plan step cites {relative}", file=sys.stderr)
    return phases


def _listed_targets(content: str) -> list[str]:
    """The paths of a procedure's `Related target files`: the target, then its companions."""
    value = (related_target_files(content) or "").replace("`", "")
    return [item.strip() for item in value.split(",") if item.strip()]


def _row_report(
    plan_text: str, entries: list[OrderedProcedure], root: Path
) -> list[dict]:
    """Per row of the Plan's target table: the covering document, a parent row, or none."""
    rows = target_rows(plan_text)
    seq_of = {row.path: row.seq for row in rows}
    documents: dict[str, list[str]] = {}
    parent: dict[str, int] = {}
    for entry in entries:
        targets = _listed_targets(entry.content)
        if not targets:
            continue
        relative = entry.path.relative_to(root).as_posix()
        documents.setdefault(targets[0], []).append(relative)
        for companion in targets[1:]:
            parent[companion] = seq_of.get(targets[0], 0)
    report: list[dict] = []
    for row in rows:
        if row.path in documents:
            covered = ", ".join(documents[row.path])
        elif row.path in parent:
            covered = f"companion of row {parent[row.path]}"
        else:
            covered = "uncovered"
        report.append({"seq": row.seq, "path": row.path, "covered_by": covered})
    return report


def _order_lines(entries: list[OrderedProcedure], work_list: list[str]) -> list[str]:
    """One line per listed pair that is out of the Plan's row order."""
    by_name = {entry.path.name: entry for entry in entries}
    listed: list[OrderedProcedure] = []
    for item in work_list:
        entry = by_name.get(Path(item).name)
        if entry is None:
            print(f"WARNING: not a procedure of this Plan: {item}", file=sys.stderr)
        else:
            listed.append(entry)
    return [
        f"{first.path.name} is listed before {second.path.name} "
        "but follows it in the Plan's row order"
        for index, first in enumerate(listed)
        for second in listed[index + 1 :]
        if first.seq > second.seq
    ]


def _print_order(
    plan: str,
    phases: list[tuple[int | str, list[dict]]],
    fmt: str,
    extra: dict[str, list] | None = None,
) -> None:
    extra = extra or {}
    if fmt == "json":
        payload: dict[str, Any] = {
            "plan": plan,
            "phases": [{"phase": label, "procedures": rows} for label, rows in phases],
            **extra,
        }
        sys.stdout.write(orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode())
        sys.stdout.write("\n")
        return
    if not phases and not extra:
        print(f"No procedures found for plan {plan}")
        return
    print(f"Plan: {plan}")
    for label, rows in phases:
        print("  Phase (unmatched)" if label == "unmatched" else f"  Phase {label}")
        for row in rows:
            gated = " [gated]" if row["gated"] else ""
            print(f"    {row['path']} [{row['status']}]{gated}")
    if "rows" in extra:
        print("  Rows")
        for row in extra["rows"]:
            print(f"    row {row['seq']} {row['path']} -> {row['covered_by']}")
    for line in extra.get("order", []):
        print(f"  order: {line}")


def cmd_order(args: argparse.Namespace) -> int:
    root = Path(args.root)
    if not root.is_dir():
        print(f"ERROR: root not found: {root}", file=sys.stderr)
        return EXIT_MISSING
    plan = resolve_plan_file(args.plan, root)
    if plan is None:
        print(f"ERROR: plan not found: {args.plan}", file=sys.stderr)
        return EXIT_MISSING
    try:
        located = plan.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        print(f"ERROR: not under the root: {args.plan}", file=sys.stderr)
        return EXIT_USAGE
    wider = args.rows or args.work_list is not None
    folders = (
        ["implementations", "implementations/done"] if wider else ["implementations"]
    )
    procedures = [
        (path, path.read_text(encoding="utf-8", errors="replace"))
        for folder in folders
        for path in sorted((root / folder).glob("*.md"))
    ]
    plan_text = plan.read_text(encoding="utf-8", errors="replace")
    entries = order_procedures(normalize_plan_path(located), plan_text, procedures)
    extra: dict[str, list] = {}
    if args.rows:
        extra["rows"] = _row_report(plan_text, entries, root)
    if args.work_list is not None:
        extra["order"] = _order_lines(entries, args.work_list)
    _print_order(args.plan, _order_phases(entries, root), args.format, extra)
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
    list_parser.add_argument("--status", help="Keep items whose status contains it")
    list_parser.add_argument("--priority", help="Keep items with this Priority")
    list_parser.add_argument(
        "--by-unit",
        action="store_true",
        help="Group procedures that declare a release unit (text output)",
    )
    trace_parser = sub.add_parser(
        "trace", help="Print the issue -> plan -> procedure lineage of one work item"
    )
    trace_parser.add_argument("path")
    order_parser = sub.add_parser(
        "order", help="List the procedures of one Plan in Plan phase order"
    )
    order_parser.add_argument("plan")
    order_parser.add_argument(
        "--rows",
        action="store_true",
        help="Also print the document that covers each target row (reads done/ too)",
    )
    order_parser.add_argument(
        "--work-list",
        nargs="+",
        metavar="PATH",
        help="Also report listed procedures that are out of the Plan's row order",
    )
    show_parser = sub.add_parser("show", help="Print named sections of work items")
    show_parser.add_argument("paths", nargs="+", metavar="path")
    show_parser.add_argument(
        "--section", action="append", dest="sections", required=True, help="Repeatable"
    )
    for each in (list_parser, trace_parser):
        each.add_argument(
            "--no-cache", action="store_true", help="Neither read nor write the cache"
        )
    for each in (list_parser, show_parser, trace_parser, order_parser):
        each.add_argument("--format", choices=("text", "json"), default="text")
        each.add_argument("--root", default=str(ROOT_DIR), help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "list": cmd_list,
        "show": cmd_show,
        "trace": cmd_trace,
        "order": cmd_order,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
