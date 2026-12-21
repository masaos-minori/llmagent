#!/usr/bin/env python3
"""tools/remove_list_lines.py - Remove completed entry lines from a Markdown work-list file.

An owner-maintained Markdown work-list file at the repository root carries one `- <path>` line per
procedure and the owner asks to delete the line of every procedure that has
completed. Doing the same line removal by hand for every batch is the repeated
operation this tool replaces: it removes exactly the named entries and reports
any name it could not find, so a typo never silently leaves a stale line.

Usage:
    python tools/remove_list_lines.py LIST_FILE NAME...

Behavior:
- Each NAME is matched against every line after stripping whitespace; a line is
  removed when its stripped text equals `- NAME` or `NAME`. Matching is exact
  (no substring matching), so similar procedure names cannot collide.
- Names that match no line are reported and make the exit code 1; the file is
  still written with the lines that were found removed.
- The file is rewritten with a single trailing newline; all other lines keep
  their order and content untouched.

Exit codes: 0 when every name was removed, 1 when any name was not found or the
file cannot be read, 2 usage error (argparse).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("list_file", help="Markdown work-list file to edit")
    parser.add_argument(
        "names", nargs="+", help="Entry paths whose list lines are removed"
    )
    args = parser.parse_args(argv)

    path = Path(args.list_file)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        print(f"[ERROR] cannot read {path}: {exc}", file=sys.stderr)
        return 1

    removed = 0
    missing: list[str] = []
    for name in args.names:
        targets = {f"- {name}", name}
        kept = [line for line in lines if line.strip() not in targets]
        if len(kept) == len(lines):
            missing.append(name)
        else:
            removed += len(lines) - len(kept)
            lines = kept

    atomic_write_text(path, "\n".join(lines) + "\n")
    remaining = sum(1 for line in lines if line.startswith("- "))
    print(f"removed {removed} line(s), {remaining} entry line(s) remain")
    for name in missing:
        print(f"[WARN] not found in {path}: {name}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
