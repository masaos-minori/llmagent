#!/usr/bin/env python3
"""tools/view_docs.py - Read-only viewer for the Markdown documents under `docs/`.

Lists documents by their Front Matter, prints the outline of one, prints named sections
of several, shows what refers to a document, and looks up the rows of `docs/00_index.md`
for a task or a file, so a workflow step can read the part it needs instead of whole
files. It never writes a file and never runs `git`.

Usage:
    python tools/view_docs.py list [--area A] [--tag T]... [--grep REGEX] [--dir SUBDIR]
        [--format {text,json}] [--root DIR]
    python tools/view_docs.py outline PATH [--format {text,json}] [--root DIR]
    python tools/view_docs.py show PATH [PATH ...] --section NAME [--section NAME ...]
        [--format {text,json}] [--root DIR]
    python tools/view_docs.py refs PATH [--format {text,json}] [--root DIR]
    python tools/view_docs.py for-file PATH [--format {text,json}] [--root DIR]
    python tools/view_docs.py for-task TEXT [--format {text,json}] [--root DIR]

`PATH` is relative to the root; `docs/` is added when the path does not exist and does not
start with it. `list` prints one line per document (path, area, title, tags, size, heading
count); `--tag` may repeat and every tag must be present, `--dir` keeps one subdirectory
of `docs/`, and `--grep` (case-insensitive) keeps documents whose text matches and prints
the first three matching lines. `outline` prints the headings with their line range and
size, ignoring `#` lines inside fenced blocks. `show` prints the body of the first
section whose heading title equals NAME (case-insensitive, any level); with several paths
or sections each is printed behind a `== PATH :: NAME` line, a missing file or section is
reported on stderr and the rest still print. `refs` prints the documents that name PATH in
`related:`, in a link, or in a backticked file name, and PATH's own `related:` entries and
links. `for-file` and `for-task` print candidate rows of the index (the task scope names a
file only sometimes, so an empty result is not proof that nothing applies).

Exit codes: 0 success; 1 a file or directory is missing; 2 usage error (including an
invalid `--grep` regex and a path outside `docs/`); 3 the section is not found. With
several paths or sections the worst applies: 2, then 1, then 3.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._docs_index import (
    DocRefs,
    IndexRow,
    build_references,
    load_index,
    match_file,
    match_task,
)
from tools._docs_markdown import STATUS_OK, Doc, discover_docs, read_doc, section_range

ROOT_DIR = Path(__file__).resolve().parent.parent

EXIT_OK = 0
EXIT_MISSING = 1
EXIT_USAGE = 2
EXIT_NO_SECTION = 3

MAX_MATCHES = 3
_MATCH_LIMIT = 160


def _json(payload: object) -> None:
    sys.stdout.write(orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode())
    sys.stdout.write("\n")


def _load_docs(root: Path) -> list[Doc]:
    return [read_doc(root, path) for path in discover_docs(root)]


def _open_doc(root: Path, arg: str) -> Doc | int:
    """The document named by `arg`, or the exit code of the problem."""
    path = root / arg
    if not path.is_file() and not arg.startswith("docs/"):
        path = root / "docs" / arg
    if not path.is_file():
        print(f"ERROR: file not found: {arg}", file=sys.stderr)
        return EXIT_MISSING
    try:
        path.resolve().relative_to((root / "docs").resolve())
    except ValueError:
        print(f"ERROR: not a document path: {arg}", file=sys.stderr)
        return EXIT_USAGE
    return read_doc(root, path)


def _fields(doc: Doc) -> dict[str, Any]:
    tags = doc.front.get("tags")
    return {
        "path": doc.rel,
        "title": str(doc.front.get("title", "")),
        "area": str(doc.front.get("area", "")),
        "tags": [str(tag) for tag in tags] if isinstance(tags, list) else [],
        "size": doc.path.stat().st_size,
        "headings": len(doc.headings),
        "front_matter": doc.front_status,
    }


def _grep_matches(doc: Doc, pattern: re.Pattern[str]) -> list[dict[str, Any]]:
    found = [
        {"line": number, "text": line.strip()[:_MATCH_LIMIT]}
        for number, line in enumerate(doc.lines, start=1)
        if pattern.search(line)
    ]
    return found[:MAX_MATCHES]


def _keep(doc: Doc, args: argparse.Namespace) -> bool:
    fields = _fields(doc)
    if args.area and fields["area"] != args.area:
        return False
    if args.tag and not set(args.tag) <= set(fields["tags"]):
        return False
    return not (args.dir and not doc.rel.startswith(f"docs/{args.dir.strip('/')}/"))


def _list_line(fields: dict[str, Any]) -> str:
    tags = ",".join(fields["tags"]) or "-"
    flag = (
        ""
        if fields["front_matter"] == STATUS_OK
        else f" (front matter: {fields['front_matter']})"
    )
    return (
        f"{fields['path']}  [{fields['area'] or '-'}]  {fields['title']}  tags={tags}  "
        f"{fields['size'] / 1024:.1f} KB  H={fields['headings']}{flag}"
    )


def _entries(
    docs: list[Doc], args: argparse.Namespace, pattern: re.Pattern[str] | None
) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """The `(fields, matching lines)` of every document that passes the filters."""
    entries: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    for doc in docs:
        if not _keep(doc, args):
            continue
        matches = _grep_matches(doc, pattern) if pattern is not None else []
        if pattern is None or matches:
            entries.append((_fields(doc), matches))
    return entries


def _print_entries(
    entries: list[tuple[dict[str, Any], list[dict[str, Any]]]], grep: bool, fmt: str
) -> None:
    if fmt == "json":
        _json([{**f, **({"matches": m} if grep else {})} for f, m in entries])
        return
    for fields, matches in entries:
        print(_list_line(fields))
        for match in matches:
            print(f"    L{match['line']}: {match['text']}")


def cmd_list(args: argparse.Namespace) -> int:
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
    _print_entries(
        _entries(_load_docs(root), args, pattern), pattern is not None, args.format
    )
    return EXIT_OK


def _outline_rows(doc: Doc) -> list[dict[str, Any]]:
    total = len(doc.lines)
    rows: list[dict[str, Any]] = []
    for position, heading in enumerate(doc.headings):
        end = next(
            (
                later.line - 1
                for later in doc.headings[position + 1 :]
                if later.level <= heading.level
            ),
            total,
        )
        rows.append(
            {
                "level": heading.level,
                "title": heading.title,
                "line": heading.line,
                "end": end,
                "lines": end - heading.line + 1,
            }
        )
    return rows


def cmd_outline(args: argparse.Namespace) -> int:
    doc = _open_doc(Path(args.root), args.path)
    if isinstance(doc, int):
        return doc
    rows = _outline_rows(doc)
    if args.format == "json":
        _json(rows)
        return EXIT_OK
    for row in rows:
        marks = "#" * row["level"]
        print(
            f"L{row['line']}-{row['end']}  {marks} {row['title']}  ({row['lines']} lines)"
        )
    return EXIT_OK


def _section_payload(doc: Doc, name: str) -> dict[str, Any] | None:
    bounds = section_range(doc.headings, len(doc.lines), name)
    if bounds is None:
        return None
    start, end = bounds
    heading = next(h for h in doc.headings if h.line == start + 1)
    return {
        "path": doc.rel,
        "section": f"{'#' * heading.level} {heading.title}",
        "line": start + 1,
        "end": end,
        "text": "\n".join(doc.lines[start + 1 : end]).strip("\n"),
    }


def _show_doc(
    doc: Doc, args: argparse.Namespace, many: bool, payloads: list[dict[str, Any]]
) -> set[int]:
    """Print or collect the requested sections of one document; the codes hit."""
    codes: set[int] = set()
    for name in args.sections:
        payload = _section_payload(doc, name)
        if payload is None:
            print(f"ERROR: section not found: {name}", file=sys.stderr)
            codes.add(EXIT_NO_SECTION)
        elif args.format == "json":
            payloads.append(payload)
        else:
            if many:
                print(f"== {doc.rel} :: {name}")
            print(payload["text"])
    return codes


def cmd_show(args: argparse.Namespace) -> int:
    root = Path(args.root)
    many = len(args.paths) > 1 or len(args.sections) > 1
    codes: set[int] = set()
    payloads: list[dict[str, Any]] = []
    for arg in args.paths:
        doc = _open_doc(root, arg)
        if isinstance(doc, int):
            codes.add(doc)
        else:
            codes |= _show_doc(doc, args, many, payloads)
    if payloads:
        _json(payloads if many else payloads[0])
    return next(
        (c for c in (EXIT_USAGE, EXIT_MISSING, EXIT_NO_SECTION) if c in codes), EXIT_OK
    )


_REF_GROUPS = (
    ("related in", "related_in"),
    ("links in", "links_in"),
    ("mentions in", "mentions_in"),
    ("related out", "related_out"),
    ("links out", "links_out"),
    ("unresolved", "unresolved"),
)


def cmd_refs(args: argparse.Namespace) -> int:
    root = Path(args.root)
    doc = _open_doc(root, args.path)
    if isinstance(doc, int):
        return doc
    refs: DocRefs = build_references(_load_docs(root))[doc.rel]
    if args.format == "json":
        _json(
            {
                "path": doc.rel,
                **{key: list(getattr(refs, key)) for _, key in _REF_GROUPS},
            }
        )
        return EXIT_OK
    print(doc.rel)
    for label, key in _REF_GROUPS:
        items = getattr(refs, key)
        print(f"  {label} ({len(items)}):")
        for item in items:
            print(f"    {item}")
    return EXIT_OK


def _row_payload(row: IndexRow) -> dict[str, Any]:
    return {
        "group": row.group,
        "scope": row.scope,
        "docs": list(row.docs),
        "others": list(row.others),
        "note": row.note,
    }


def _print_rows(label: str, rows: list[IndexRow], fmt: str) -> int:
    if fmt == "json":
        _json([_row_payload(row) for row in rows])
        return EXIT_OK
    print(f"candidates for {label}: {len(rows)} row(s)")
    for row in rows:
        print(f"[{row.group}] {row.scope}")
        print(f"  docs: {' + '.join(row.docs) or '-'}")
        if row.others:
            print(f"  other: {' + '.join(row.others)}")
        if row.note:
            print(f"  note: {row.note}")
    return EXIT_OK


def cmd_for_file(args: argparse.Namespace) -> int:
    rows = match_file(load_index(Path(args.root)), args.path)
    return _print_rows(args.path, rows, args.format)


def cmd_for_task(args: argparse.Namespace) -> int:
    rows = match_task(load_index(Path(args.root)), args.text)
    return _print_rows(args.text, rows, args.format)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only documentation viewer.")
    sub = parser.add_subparsers(dest="command", required=True)
    list_parser = sub.add_parser("list", help="List documents with their Front Matter")
    list_parser.add_argument("--area", help="Keep documents of this area")
    list_parser.add_argument(
        "--tag", action="append", help="Repeatable; all must match"
    )
    list_parser.add_argument("--grep", help="Keep documents matching this regex")
    list_parser.add_argument("--dir", help="Keep one subdirectory of docs/")
    outline_parser = sub.add_parser("outline", help="Print the headings of a document")
    outline_parser.add_argument("path")
    show_parser = sub.add_parser("show", help="Print named sections of documents")
    show_parser.add_argument("paths", nargs="+", metavar="path")
    show_parser.add_argument(
        "--section", action="append", dest="sections", required=True, help="Repeatable"
    )
    refs_parser = sub.add_parser("refs", help="Print what refers to a document")
    refs_parser.add_argument("path")
    file_parser = sub.add_parser("for-file", help="Index rows naming a file")
    file_parser.add_argument("path")
    task_parser = sub.add_parser(
        "for-task", help="Index rows whose task scope has a text"
    )
    task_parser.add_argument("text")
    for each in (
        list_parser,
        outline_parser,
        show_parser,
        refs_parser,
        file_parser,
        task_parser,
    ):
        each.add_argument("--format", choices=("text", "json"), default="text")
        each.add_argument("--root", default=str(ROOT_DIR), help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "list": cmd_list,
        "outline": cmd_outline,
        "show": cmd_show,
        "refs": cmd_refs,
        "for-file": cmd_for_file,
        "for-task": cmd_for_task,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
