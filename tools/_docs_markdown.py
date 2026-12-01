"""tools/_docs_markdown.py - Parsing of the Markdown documents under `docs/`.

Not a CLI; `view_docs.py` and `_docs_index.py` import it. It enumerates the documents of
a root, parses their Front Matter, lists their headings outside fenced code blocks, gives
the line range of a section, and lists the inline links of a document. It writes nothing
and never raises on the content of a document: a Front Matter block that cannot be parsed
is reported as a status.

The heading scan skips fenced blocks because some documents hold `# ` lines inside them;
`_workitem_markdown.py` does not, and is not used for headings.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

STATUS_NONE = "none"
STATUS_OK = "ok"
STATUS_ERROR = "error"

_HEADING_RE = re.compile(r"^(#{1,6}) (.+?)\s*$")
_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:|^//")
_FENCES = ("```", "~~~")


@dataclass(frozen=True)
class Heading:
    """An ATX heading: its level (1 to 6), title text, and 1-indexed line number."""

    level: int
    title: str
    line: int


@dataclass(frozen=True)
class Link:
    """An inline link: its line, the path before `#`, the anchor, and whether external."""

    line: int
    path: str
    anchor: str
    external: bool


@dataclass(frozen=True)
class Doc:
    """One document: its text lines, Front Matter, and headings."""

    path: Path
    rel: str
    lines: tuple[str, ...]
    front: dict[str, Any]
    front_status: str
    body_start: int
    headings: tuple[Heading, ...]


@dataclass(frozen=True)
class DocFile:
    """A documentation file as the checkers read it: its path, its path relative to
    the docs directory, and its lines."""

    path: Path
    rel_path: str  # relative to the docs directory
    lines: list[str] = field(default_factory=list)


def discover_md_files(docs_dir: Path, *, prefix: str = "") -> list[DocFile]:
    """The `*.md` files under `docs_dir` whose names start with `prefix`.

    The scan is recursive and sorted by path; each file is read as strict UTF-8, so a
    file with an invalid byte raises `UnicodeDecodeError`.
    """
    result: list[DocFile] = []
    for path in sorted(p for p in docs_dir.rglob(f"{prefix}*.md") if p.is_file()):
        content = path.read_text(encoding="utf-8")
        result.append(
            DocFile(
                path=path,
                rel_path=str(path.relative_to(docs_dir)),
                lines=content.splitlines(),
            )
        )
    return result


def discover_docs(root: Path) -> list[Path]:
    """The `*.md` files under `<root>/docs`, sorted by path (empty without `docs/`)."""
    docs = root / "docs"
    if not docs.is_dir():
        return []
    return sorted(path for path in docs.rglob("*.md") if path.is_file())


def split_front_matter(lines: Sequence[str]) -> tuple[str, dict[str, Any], int]:
    """The status, mapping, and body start index of a document's Front Matter.

    A first line `---` and a later line `---` delimit the block. An unclosed block,
    invalid YAML, or a block that is not a mapping gives `error`, an empty mapping, and
    body start 0; no first-line `---` gives `none`; an empty block is an empty mapping.
    """
    if not lines or lines[0].strip() != "---":
        return STATUS_NONE, {}, 0
    end = next(
        (index for index in range(1, len(lines)) if lines[index].strip() == "---"),
        None,
    )
    if end is None:
        return STATUS_ERROR, {}, 0
    try:
        data = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError:
        return STATUS_ERROR, {}, 0
    if data is None:
        return STATUS_OK, {}, end + 1
    if not isinstance(data, dict):
        return STATUS_ERROR, {}, 0
    return STATUS_OK, data, end + 1


def _unfenced(lines: Sequence[str], start: int) -> Iterator[tuple[int, str]]:
    """The `(index, line)` pairs from `start` that are outside fenced code blocks."""
    marker: str | None = None
    for index in range(start, len(lines)):
        stripped = lines[index].lstrip()
        if marker is None:
            if stripped.startswith(_FENCES):
                marker = stripped[:3]
                continue
            yield index, lines[index]
        elif stripped.startswith(marker):
            marker = None


def find_headings(lines: Sequence[str], start: int = 0) -> list[Heading]:
    """The ATX headings from line index `start`, ignoring fenced code blocks."""
    headings: list[Heading] = []
    for index, line in _unfenced(lines, start):
        match = _HEADING_RE.match(line)
        if match is not None:
            headings.append(Heading(len(match.group(1)), match.group(2), index + 1))
    return headings


def section_range(
    headings: Sequence[Heading], total: int, name: str
) -> tuple[int, int] | None:
    """The 0-indexed `[start, end)` lines of the first section titled `name`.

    The match ignores case and level; leading `#` marks on `name` are ignored. A section
    ends at the next heading of the same or a higher level, or at the end of the file.
    """
    wanted = name.lstrip("#").strip().casefold()
    for position, heading in enumerate(headings):
        if heading.title.casefold() != wanted:
            continue
        for later in headings[position + 1 :]:
            if later.level <= heading.level:
                return heading.line - 1, later.line - 1
        return heading.line - 1, total
    return None


def find_links(lines: Sequence[str], start: int = 0) -> list[Link]:
    """The inline Markdown links from line index `start`, ignoring fenced code blocks."""
    links: list[Link] = []
    for index, line in _unfenced(lines, start):
        for match in _LINK_RE.finditer(line):
            tokens = match.group(1).strip().split()
            if not tokens:
                continue
            target = tokens[0].strip("<>")
            path, _, anchor = target.partition("#")
            links.append(Link(index + 1, path, anchor, bool(_SCHEME_RE.match(target))))
    return links


def read_doc(root: Path, path: Path) -> Doc:
    """Read one document of the tree at `root`."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = tuple(text.splitlines())
    status, front, body_start = split_front_matter(lines)
    return Doc(
        path=path,
        rel=path.relative_to(root).as_posix(),
        lines=lines,
        front=front,
        front_status=status,
        body_start=body_start,
        headings=tuple(find_headings(lines, body_start)),
    )
