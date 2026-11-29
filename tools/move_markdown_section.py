#!/usr/bin/env python3
"""tools/move_markdown_section.py

Move a text region between two Markdown files verbatim and prove the text is unchanged.

The region runs from the start of an exact start anchor to the end of an exact end anchor,
inclusive; each anchor must occur exactly once in the source. Without `--end` the region
runs to the end of the section that contains the start anchor. The region is placed at the
end of an existing destination section (`--after-heading`) or under a heading created at
the end of the destination (`--create-heading`), and is removed from the source or replaced
by `--replace-with`.

Before any write the tool checks that the region, with all whitespace collapsed, occurs in
the new destination and, when nothing replaces it, no longer occurs in the new source. It
prints the sizes of both files before and after, then writes the destination and the source
through `_atomic_write.stage_write`. The moved text is never edited. For a skill file run
`tools/check_skills_heading_cycles.py` afterwards.

Usage:
    uv run python tools/move_markdown_section.py --source S --start TEXT [--end TEXT] \\
        --dest D (--after-heading HEADING | --create-heading HEADING) \\
        [--replace-with TEXT] [--dry-run]

Exit codes:
    0  Moved (or a dry run that would move)
    1  Refused: a missing or ambiguous anchor or heading, the same file twice, or a failed
       equality check; nothing was written
    2  Usage error
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import (
    StagedWrite,
    add_dry_run_argument,
    print_dry_run,
    stage_write,
)

_HEADING_RE = re.compile(r"^(#{1,6}) ")
_FENCE_RE = re.compile(r"^(```|~~~)")


class Refusal(Exception):
    """A reason the move was refused; nothing is written."""


def normalize(text: str) -> str:
    """Collapse every run of whitespace to one space and strip the ends."""
    return " ".join(text.split())


def parse_headings(text: str) -> list[tuple[int, int, str]]:
    """Return `(offset, level, line)` for each ATX heading outside fenced code."""
    headings: list[tuple[int, int, str]] = []
    in_fence = False
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\n")
        if _FENCE_RE.match(stripped):
            in_fence = not in_fence
        elif not in_fence:
            match = _HEADING_RE.match(stripped)
            if match:
                headings.append((offset, len(match.group(1)), stripped))
        offset += len(line)
    return headings


def find_unique(text: str, anchor: str, what: str) -> int:
    """Return the offset of `anchor`; refuse when it is empty, missing, or ambiguous."""
    if not anchor:
        raise Refusal(f"{what} anchor is empty")
    count = text.count(anchor)
    if count == 0:
        raise Refusal(f"{what} anchor not found")
    if count > 1:
        raise Refusal(f"{what} anchor occurs {count} times")
    return text.index(anchor)


def _section_end(text: str, level: int, after: int) -> int:
    """Offset of the next heading at `level` or higher after `after`, else the end."""
    for offset, heading_level, _line in parse_headings(text):
        if offset > after and heading_level <= level:
            return offset
    return len(text)


def select_region(text: str, start: str, end: str | None) -> tuple[int, int]:
    """Return the `(begin, end)` offsets of the region between the anchors."""
    begin = find_unique(text, start, "start")
    if end is not None:
        stop = find_unique(text, end, "end") + len(end)
        if stop < begin + len(start):
            raise Refusal("end anchor precedes the start anchor")
        return begin, stop
    level = 0
    for offset, heading_level, _line in parse_headings(text):
        if offset <= begin:
            level = heading_level
    stop = _section_end(text, level or 6, begin)
    return begin, begin + len(text[begin:stop].rstrip())


def remove_or_replace(text: str, span: tuple[int, int], replacement: str | None) -> str:
    """Replace the span, or remove it and collapse the blank lines around it."""
    left, right = text[: span[0]], text[span[1] :]
    if replacement is not None:
        return left + replacement + right
    if not left.strip():
        return right.lstrip("\n")
    if not right.strip():
        return left.rstrip("\n") + "\n"
    return left.rstrip("\n") + "\n\n" + right.lstrip("\n")


def place(dest: str, heading: str, region: str, *, create: bool) -> str:
    """Return the destination text with the region added under the heading."""
    block = region.strip("\n")
    if create:
        return dest.rstrip("\n") + f"\n\n{heading}\n\n{block}\n"
    matches = [h for h in parse_headings(dest) if h[2] == heading]
    if not matches:
        raise Refusal(f"destination heading not found: {heading}")
    if len(matches) > 1:
        raise Refusal(f"destination heading occurs {len(matches)} times: {heading}")
    offset, level, _line = matches[0]
    end = _section_end(dest, level, offset)
    head, rest = dest[:end].rstrip("\n"), dest[end:]
    out = f"{head}\n\n{block}\n"
    return out + (f"\n{rest}" if rest.strip() else "")


def verify(region: str, new_source: str, new_dest: str, *, replaced: bool) -> None:
    """Refuse unless the region moved unchanged (whitespace collapsed)."""
    needle = normalize(region)
    if needle not in normalize(new_dest):
        raise Refusal("equality check failed: the region is not in the destination")
    if not replaced and needle in normalize(new_source):
        raise Refusal("equality check failed: the region is still in the source")


def _size(text: str) -> int:
    return len(text.encode("utf-8"))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().splitlines()[0]
    )
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end")
    parser.add_argument("--dest", required=True, type=Path)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--after-heading")
    where.add_argument("--create-heading")
    parser.add_argument("--replace-with")
    add_dry_run_argument(parser)
    return parser.parse_args(argv)


def _plan(args: argparse.Namespace) -> tuple[str, str, str, str]:
    """Return the old and new source and destination texts, verified."""
    if args.source.resolve() == args.dest.resolve():
        raise Refusal("source and destination are the same file")
    for path in (args.source, args.dest):
        if not path.is_file():
            raise Refusal(f"file not found: {path}")
    old_src = args.source.read_text(encoding="utf-8")
    old_dest = args.dest.read_text(encoding="utf-8")
    span = select_region(old_src, args.start, args.end)
    region = old_src[span[0] : span[1]]
    new_src = remove_or_replace(old_src, span, args.replace_with)
    heading = args.create_heading or args.after_heading
    new_dest = place(old_dest, heading, region, create=args.create_heading is not None)
    verify(region, new_src, new_dest, replaced=args.replace_with is not None)
    return old_src, new_src, old_dest, new_dest


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        old_src, new_src, old_dest, new_dest = _plan(args)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    print(f"source: {_size(old_src)} -> {_size(new_src)} bytes")
    print(f"dest: {_size(old_dest)} -> {_size(new_dest)} bytes")
    print("equality: ok")
    if args.dry_run:
        print_dry_run(args.source, old_src, new_src)
        print_dry_run(args.dest, old_dest, new_dest)
        return 0
    staged: list[StagedWrite] = []
    try:
        staged.append(stage_write(args.dest, new_dest))
        staged.append(stage_write(args.source, new_src))
        for item in staged:
            item.commit()
    except BaseException:
        for item in staged:
            item.discard()
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
