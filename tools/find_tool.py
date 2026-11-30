#!/usr/bin/env python3
"""tools/find_tool.py - Find a tool by keyword in tools/TOOL_DESCRIPTIONS.md.

Searches every table row of the description file whose first cell names a `*.py` tool, and
prints one short line per matching tool: name, category, and the first sentence of its
description. It reads the file as it is and writes nothing, so choosing a tool does not need
the whole 130 KB file.

Usage:
    python tools/find_tool.py KEYWORD [KEYWORD ...] [--format {text,json}] [--limit N]
        [--file PATH]

- A tool matches when every keyword (case-insensitive substring) occurs in its name, its
  category, or any row of any table that names it, so a tool described only in a secondary
  table is found too. Name matches rank first, then category matches, then the rest.
- The description shown is the `Purpose` or `Description` column of the first table that has
  one (else the longest cell of the first row), and the category is that table's `Category`
  column, else its nearest `## ` heading; its first sentence is cut at the first `.`, `!` or `?` that ends a sentence outside
  backticks, and at 160 characters with `...` when it has none or is longer.
- `--limit` (default 15) caps the lines; a final line counts the matches left out.

Exit codes: 0 at least one match; 1 no match; 2 usage error or the file is missing.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import orjson

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import is_separator_cells, is_table_line, split_cells

DESCRIPTIONS_DOC = Path(__file__).resolve().parent / "TOOL_DESCRIPTIONS.md"
DEFAULT_LIMIT = 15
SENTENCE_LIMIT = 160

_TOOL_RE = re.compile(r"`([A-Za-z0-9_]+\.py)`")
_TEXT_COLUMNS = ("purpose", "description")
_ABBREVIATIONS = ("e.g", "i.e", "etc", "vs")


@dataclass
class Entry:
    """One tool: its first description, its category, and every row's text for matching."""

    name: str
    category: str
    description: str
    text: str
    described: bool = False


def first_sentence(description: str, limit: int = SENTENCE_LIMIT) -> str:
    """The first sentence of a description, at most `limit` characters."""
    plain = " ".join(description.split())
    in_code = False
    end = len(plain)
    for index, char in enumerate(plain):
        if char == "`":
            in_code = not in_code
        elif char in ".!?" and not in_code:
            ends_word = index + 1 == len(plain) or plain[index + 1] == " "
            head = plain[: index + 1].lower()
            if ends_word and not head.endswith(_ABBREVIATIONS_DOTTED):
                end = index + 1
                break
    sentence = plain[:end]
    if len(sentence) > limit:
        sentence = sentence[: limit - 3].rsplit(" ", 1)[0] + "..."
    return sentence


_ABBREVIATIONS_DOTTED = tuple(f"{a}." for a in _ABBREVIATIONS)


def parse_entries(text: str) -> dict[str, Entry]:
    """Every tool named in the first cell of a table row, keyed by file name."""
    entries: dict[str, Entry] = {}
    section = ""
    header: list[str] = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("## "):
            section = line[3:].strip()
        if not is_table_line(line):
            header = []
            continue
        cells = split_cells(line)
        if is_separator_cells(cells):
            continue
        if not header and index + 1 < len(lines) and is_table_line(lines[index + 1]):
            if is_separator_cells(split_cells(lines[index + 1])):
                header = [cell.lower() for cell in cells]
                continue
        names = _TOOL_RE.findall(cells[0]) if cells else []
        if not names:
            continue
        category = _cell(header, cells, ("category",)) or section
        described = _cell(header, cells, _TEXT_COLUMNS)
        description = described or max(cells[1:] or [""], key=len)
        for name in names:
            known = entries.get(name)
            if known is None:
                entries[name] = Entry(
                    name, category, description, " ".join(cells[1:]), bool(described)
                )
                continue
            known.text += " " + " ".join(cells[1:])
            if described and not known.described:
                known.category = category
                known.description = described
                known.described = True
    return entries


def _cell(header: list[str], cells: list[str], names: tuple[str, ...]) -> str:
    for column, title in enumerate(header):
        if title in names and column < len(cells):
            return cells[column]
    return ""


def search(entries: dict[str, Entry], words: list[str]) -> list[Entry]:
    """Entries holding every word, name matches first, then category matches."""
    lowered = [word.lower() for word in words]
    ranked: list[tuple[int, str, Entry]] = []
    for entry in entries.values():
        name, category = entry.name.lower(), entry.category.lower()
        haystack = f"{name} {category} {entry.text.lower()}"
        if not all(word in haystack for word in lowered):
            continue
        score = 2 * all(word in name for word in lowered)
        score += all(word in f"{name} {category}" for word in lowered)
        ranked.append((-score, entry.name, entry))
    return [entry for _score, _name, entry in sorted(ranked, key=lambda r: r[:2])]


def _line(entry: Entry) -> str:
    return f"{entry.name}  [{entry.category}]  {first_sentence(entry.description)}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Find a tool by keyword.")
    parser.add_argument("keywords", nargs="+", help="every keyword must match")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--file", type=Path, default=DESCRIPTIONS_DOC)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.file.is_file():
        print(f"ERROR: {args.file} not found", file=sys.stderr)
        return 2
    entries = parse_entries(args.file.read_text(encoding="utf-8"))
    found = search(entries, args.keywords)
    shown = found[: max(args.limit, 0)]
    if args.format == "json":
        payload = [
            {
                "name": e.name,
                "category": e.category,
                "summary": first_sentence(e.description),
            }
            for e in shown
        ]
        sys.stdout.write(
            orjson.dumps(payload, option=orjson.OPT_INDENT_2).decode() + "\n"
        )
    else:
        for entry in shown:
            print(_line(entry))
        if len(found) > len(shown):
            print(
                f"... {len(found) - len(shown)} more (narrow the keywords or raise --limit)"
            )
        if not found:
            print("no match")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
