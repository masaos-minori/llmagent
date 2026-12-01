"""tools/_docs_index.py - The documentation index and the references between documents.

Not a CLI; `view_docs.py` imports it. It reads the "Document References by Task" tables of
`docs/00_index.md` into rows, matches a file or a text against the task scopes, and
computes which documents refer to which through `related:` entries, inline links, and
backticked mentions of a document file name. It writes nothing and holds no document
name. A match is a list of candidate rows, not a claim of completeness.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from tools._docs_markdown import Doc, Heading, find_headings, find_links, section_range
from tools._workitem_markdown import split_cells

_SECTION_TITLE = "Document References by Task"
_INDEX_RELATIVE = ("docs", "00_index.md")
_BACKTICKED = re.compile(r"`([^`]+)`")
_DOC_PATH = re.compile(r"^(?:\d{2}_[^/]+/)?[^/]+\.md$")
_NOTE = re.compile(r"\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*$")
_MENTION = re.compile(r"`(?:[^`\s]*/)?([^`/\s]+\.md)`")


@dataclass(frozen=True)
class IndexRow:
    """One row of an index table: its group, task scope, documents, and note."""

    group: str
    scope: str
    docs: tuple[str, ...]
    others: tuple[str, ...]
    note: str


@dataclass(frozen=True)
class DocRefs:
    """The references of one document, each a sorted tuple of document paths."""

    related_in: tuple[str, ...]
    links_in: tuple[str, ...]
    mentions_in: tuple[str, ...]
    related_out: tuple[str, ...]
    links_out: tuple[str, ...]
    unresolved: tuple[str, ...]


def _split_reference_cell(cell: str) -> tuple[tuple[str, ...], tuple[str, ...], str]:
    """The document paths, other paths, and trailing note of a reference cell."""
    note_match = _NOTE.search(cell)
    note = note_match.group(1).strip() if note_match else ""
    references = cell[: note_match.start()] if note_match else cell
    docs: list[str] = []
    others: list[str] = []
    for token in _BACKTICKED.findall(references):
        (docs if _DOC_PATH.match(token) else others).append(token)
    return tuple(docs), tuple(others), note


def _parse_row(line: str, group: str) -> IndexRow | None:
    """The row of one table line, or `None` for a header, separator, or pathless row."""
    cells = split_cells(line)
    if len(cells) != 2 or cells[0] == "Task scope" or set(cells[0]) <= set("-: "):
        return None
    docs, others, note = _split_reference_cell(cells[1])
    if not docs and not others:
        return None
    return IndexRow(group, cells[0], docs, others, note)


def _index_lines(root: Path) -> list[str]:
    try:
        return (
            root.joinpath(*_INDEX_RELATIVE)
            .read_text(encoding="utf-8", errors="replace")
            .splitlines()
        )
    except OSError:
        return []


def _group_title(groups: Sequence[Heading], index: int) -> str:
    """The title of the nearest group heading above line index `index`."""
    return next((h.title for h in reversed(groups) if h.line - 1 < index), "")


def load_index(root: Path) -> list[IndexRow]:
    """The rows of the "Document References by Task" tables of `docs/00_index.md`.

    A missing file or section gives an empty list; header, separator, and rows that name
    no path are skipped.
    """
    lines = _index_lines(root)
    headings = find_headings(lines)
    bounds = section_range(headings, len(lines), _SECTION_TITLE)
    if bounds is None:
        return []
    groups = [
        h for h in headings if h.level >= 3 and bounds[0] < h.line - 1 < bounds[1]
    ]
    parsed = (
        _parse_row(lines[index], _group_title(groups, index))
        for index in range(bounds[0], bounds[1])
        if lines[index].lstrip().startswith("|")
    )
    return [row for row in parsed if row is not None]


def match_file(rows: Sequence[IndexRow], path: str) -> list[IndexRow]:
    """The rows whose task scope contains the base name of `path` as a whole word."""
    name = posixpath.basename(path)
    if not name:
        return []
    pattern = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w.-])")
    return [row for row in rows if pattern.search(row.scope)]


def match_task(rows: Sequence[IndexRow], text: str) -> list[IndexRow]:
    """The rows whose task scope contains `text`, ignoring case."""
    wanted = text.casefold()
    return [row for row in rows if wanted in row.scope.casefold()]


def _resolve_link(source: str, target: str, known: set[str]) -> str | None:
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
    return resolved if resolved in known else None


@dataclass
class _Outgoing:
    """The outgoing references of one document, as sets of document paths."""

    related: set[str]
    links: set[str]
    mentions: set[str]
    unresolved: set[str]


def _related_targets(doc: Doc, by_name: dict[str, str]) -> tuple[set[str], set[str]]:
    """The documents a `related:` list names and the entries that name none."""
    resolved: set[str] = set()
    unresolved: set[str] = set()
    raw = doc.front.get("related")
    for entry in raw if isinstance(raw, list) else []:
        target = by_name.get(posixpath.basename(str(entry)))
        if target is None:
            unresolved.add(str(entry))
        elif target != doc.rel:
            resolved.add(target)
    return resolved, unresolved


def _link_targets(doc: Doc, known: set[str]) -> tuple[set[str], set[str]]:
    """The documents the body links to and the `.md` targets that name none."""
    resolved: set[str] = set()
    unresolved: set[str] = set()
    for link in _body_links(doc):
        target = _resolve_link(doc.rel, link, known)
        if target is None:
            unresolved.add(link)
        elif target != doc.rel:
            resolved.add(target)
    return resolved, unresolved


def _mention_targets(doc: Doc, by_name: dict[str, str]) -> set[str]:
    """The documents whose file name the body mentions in backticks."""
    names = {
        name for line in doc.lines[doc.body_start :] for name in _MENTION.findall(line)
    }
    targets = {by_name[name] for name in names if name in by_name}
    targets.discard(doc.rel)
    return targets


def _outgoing(doc: Doc, by_name: dict[str, str], known: set[str]) -> _Outgoing:
    related, lost_related = _related_targets(doc, by_name)
    links, lost_links = _link_targets(doc, known)
    return _Outgoing(
        related, links, _mention_targets(doc, by_name), lost_related | lost_links
    )


def build_references(docs: Sequence[Doc]) -> dict[str, DocRefs]:
    """The references of every document, keyed by its path relative to the root.

    `related:` entries resolve by base name, inline links against the linking
    document's directory, and backticked `*.md` file names by base name. A `related:`
    entry or `.md` link target that names no document is listed as unresolved.
    """
    known = {doc.rel for doc in docs}
    by_name = {posixpath.basename(doc.rel): doc.rel for doc in docs}
    out = {doc.rel: _outgoing(doc, by_name, known) for doc in docs}
    related = {rel: item.related for rel, item in out.items()}
    links = {rel: item.links for rel, item in out.items()}
    mentions = {rel: item.mentions for rel, item in out.items()}
    return {
        rel: DocRefs(
            related_in=_incoming(related, rel),
            links_in=_incoming(links, rel),
            mentions_in=_incoming(mentions, rel),
            related_out=tuple(sorted(related[rel])),
            links_out=tuple(sorted(links[rel])),
            unresolved=tuple(sorted(out[rel].unresolved)),
        )
        for rel in sorted(known)
    }


def _body_links(doc: Doc) -> list[str]:
    """The `.md` link paths of a document's body, external links left out."""
    return [
        link.path
        for link in find_links(doc.lines, doc.body_start)
        if not link.external and link.path.endswith(".md")
    ]


def _incoming(outgoing: dict[str, set[str]], rel: str) -> tuple[str, ...]:
    return tuple(
        sorted(source for source, targets in outgoing.items() if rel in targets)
    )
