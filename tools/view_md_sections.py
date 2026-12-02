#!/usr/bin/env python3
"""tools/view_md_sections.py - Print named sections of one Markdown file.

Reads one Markdown file under the repository and prints each requested section
verbatim, so a caller that needs a few sections of a large instruction file does
not read the whole file. A section is its heading line and the body up to the next
heading of the same or a higher level; a heading-like line inside a fenced code
block does not end a section. Read-only: nothing is written.

Usage:
    python tools/view_md_sections.py FILE --section "<heading line>" [--section ...]

Each heading is the full heading line including its `#` marks (for example
`"### Evidence labels"`) and is matched exactly. Sections are printed in request
order, separated by one blank line.

Fail closed: when any requested heading is absent the tool prints nothing to
standard output, names each missing heading on standard error, and exits 1, so a
renamed heading is never mistaken for an empty section.

Exit codes: 0 every section printed; 1 a heading is missing; 2 usage error, a missing
or unreadable file, a path that is not a Markdown file, or a path outside the
repository.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import section_bounds

REPO_ROOT = Path(__file__).resolve().parent.parent

_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def _mask_fences(lines: list[str]) -> list[str]:
    """Return *lines* with every fenced-block line (fences included) emptied.

    A fence opens with three or more backticks or tildes and closes with a line of the
    same character and at least the same length. Searching the masked copy keeps a
    `#` line inside a fence from ending a section.
    """
    masked: list[str] = []
    fence: str | None = None
    for line in lines:
        match = _FENCE_RE.match(line)
        if match is not None:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            masked.append("")
            continue
        masked.append("" if fence is not None else line)
    return masked


def extract_sections(
    lines: list[str], headings: list[str]
) -> tuple[list[str], list[str]]:
    """Return (section texts in request order, missing headings).

    The bounds come from the masked lines; the text is sliced from the original
    lines so fenced code inside a section is printed unchanged.
    """
    masked = _mask_fences(lines)
    found: list[str] = []
    missing: list[str] = []
    for heading in headings:
        bounds = section_bounds(masked, heading)
        if bounds is None:
            missing.append(heading)
            continue
        start, end = bounds
        found.append("\n".join(lines[start:end]).rstrip("\n"))
    return found, missing


def _resolve_markdown_path(raw: str) -> tuple[Path | None, str]:
    """Resolve *raw* to a Markdown file under the repository, or return a message."""
    path = Path(raw)
    candidate = (path if path.is_absolute() else REPO_ROOT / path).resolve()
    if candidate.suffix != ".md":
        return None, f"not a Markdown file: {raw}"
    try:
        candidate.relative_to(REPO_ROOT)
    except ValueError:
        return None, f"path outside the repository: {raw}"
    return candidate, ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Print named sections of one Markdown file, failing closed."
    )
    parser.add_argument("file", help="Markdown file under the repository")
    parser.add_argument(
        "--section",
        action="append",
        required=True,
        dest="sections",
        help='Full heading line, for example "### Evidence labels" (repeatable)',
    )
    args = parser.parse_args(argv)
    path, error = _resolve_markdown_path(args.file)
    if path is None:
        print(f"error: {error}", file=sys.stderr)
        return 2
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
        return 2
    found, missing = extract_sections(text.splitlines(), args.sections)
    if missing:
        for heading in missing:
            print(
                f"error: heading not found: {heading} in {args.file}", file=sys.stderr
            )
        return 1
    sys.stdout.write("\n\n".join(found) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
