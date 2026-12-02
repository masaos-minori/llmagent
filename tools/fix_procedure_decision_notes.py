#!/usr/bin/env python3
"""tools/fix_procedure_decision_notes.py — record a maintainer decision in a procedure.

Inserts one bullet at the end of the procedure document's `## Assumptions` section stating
the value the maintainer decided for an open Plan Unknown, so the implementation runs on a
recorded decision instead of an invented value. Idempotent: a document whose section already
carries the text is left unchanged.

Usage:
    python tools/fix_procedure_decision_notes.py PROC_PATH --text TEXT [--date YYYY-MM-DD] [--dry-run]

Options:
    PROC_PATH   Implementation procedure document (the `## Assumptions` section must exist)
    --text TEXT Decision body, without the bullet marker
    --date      Decision date (default: today)
    --dry-run   Print the intended change as a unified diff, write nothing
"""

from __future__ import annotations

import argparse
import difflib
import sys
from datetime import date
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text
from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT
from tools._workitem_markdown import section_bounds

ASSUMPTIONS_HEADING = "## Assumptions"


def build_bullet(text: str, decision_date: str) -> str:
    """Render the decision line in the bullet form the Assumptions section uses."""
    return f"- Maintainer decision ({decision_date}): {text}"


def insert_decision(
    content: str, text: str, decision_date: str
) -> tuple[str, bool, str]:
    """Return (new content, changed, message) for one procedure document.

    `changed` is False when the text is already recorded in the Assumptions section.
    Raises `ValueError` when the section is missing.
    """
    lines = content.splitlines()
    bounds = section_bounds(lines, ASSUMPTIONS_HEADING)
    if bounds is None:
        raise ValueError(f"no {ASSUMPTIONS_HEADING} section in the document")

    bullet = build_bullet(text, decision_date)
    body = lines[bounds[0] + 1 : bounds[1]]
    if any(text in line for line in body):
        return content, False, "already recorded"

    end = bounds[1]
    while end > bounds[0] + 1 and not lines[end - 1].strip():
        end -= 1
    new_lines = lines[:end] + [bullet] + lines[end:]
    return "\n".join(new_lines) + ("\n" if content.endswith("\n") else ""), True, bullet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Record a maintainer decision on an open Unknown in a procedure document"
    )
    parser.add_argument("proc_path", help="Implementation procedure document path")
    parser.add_argument(
        "--text", required=True, help="Decision body without the bullet marker"
    )
    parser.add_argument(
        "--date",
        default=date.today().strftime("%Y-%m-%d"),
        help="Decision date (default: today)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the intended change as a unified diff and write nothing",
    )
    args = parser.parse_args(argv)

    path = Path(args.proc_path)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.is_file():
        print(f"not a file: {path}", file=sys.stderr)
        return EXIT_ERROR

    content = path.read_text(encoding="utf-8")
    try:
        new_content, changed, message = insert_decision(content, args.text, args.date)
    except ValueError as error:
        print(f"{path}: {error}", file=sys.stderr)
        return EXIT_FINDINGS

    if not changed:
        print(f"{path}: no change ({message})")
        return EXIT_OK

    if args.dry_run:
        diff = difflib.unified_diff(
            content.splitlines(),
            new_content.splitlines(),
            fromfile=str(path),
            tofile=str(path),
            lineterm="",
        )
        print("\n".join(diff))
        return EXIT_OK

    atomic_write_text(path, new_content)
    print(f"{path}: {message}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
