#!/usr/bin/env python3
"""tools/remove_list_lines.py - Remove completed entry lines from a Markdown work-list file.

An owner-maintained Markdown work-list file at the repository root carries one `- <path>` line per
procedure and the owner asks to delete the line of every procedure that has
completed. Doing the same line removal by hand for every batch is the repeated
operation this tool replaces: it removes exactly the named entries and reports
any name it could not find, so a typo never silently leaves a stale line.

Usage:
    python tools/remove_list_lines.py LIST_FILE NAME... [--dry-run]
    python tools/remove_list_lines.py LIST_FILE --prefix implementations/PLAN_ID_ [--dry-run]

Behavior with NAMEs:
- Each NAME is matched against every line after stripping whitespace; a line is
  removed when its stripped text equals `- NAME` or `NAME`. Matching is exact
  (no substring matching), so similar procedure names cannot collide.
- Names that match no line are reported and make the exit code 1; the file is
  still written with the lines that were found removed.

Behavior with --prefix (names and --prefix are mutually exclusive):
- Every line containing the prefix is matched. A matched line is removed only when
  every matched procedure is archived, that is present under `implementations/done/`
  (relative to the working directory) and no longer at its pending path. One
  unarchived match removes nothing.

In both modes the file is rewritten with a single trailing newline; all other lines keep
their order and content untouched. `--dry-run` prints the change and writes nothing.

Exit codes: 0 on success, 1 when a name was not found, a matched procedure is not
archived, no line matches the prefix, or the file cannot be read, 2 usage error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text, print_dry_run

DONE_DIR = "implementations/done"


def _archived(path: str) -> bool:
    """Whether a procedure path is archived and no longer pending."""
    return Path(DONE_DIR, Path(path).name).exists() and not Path(path).exists()


def _write(path: Path, text: str, lines: list[str], dry_run: bool) -> bool:
    """Write `lines` back, or print the change; return whether the file was written."""
    new = "\n".join(lines) + "\n"
    if dry_run:
        print_dry_run(path, text, new)
        return False
    atomic_write_text(path, new)
    return True


def _remove_prefix(path: Path, text: str, prefix: str, dry_run: bool) -> int:
    lines = text.splitlines()
    matched = [line for line in lines if prefix in line]
    if not matched:
        print(f"{path}: no line matches {prefix}", file=sys.stderr)
        return 1
    blocked = [
        line for line in matched if not _archived(line.removeprefix("- ").strip())
    ]
    if blocked:
        for line in blocked:
            print(f"not archived: {line}", file=sys.stderr)
        return 1
    if _write(path, text, [line for line in lines if prefix not in line], dry_run):
        print(f"Removed {len(matched)} lines from {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("list_file", help="Markdown work-list file to edit")
    parser.add_argument(
        "names", nargs="*", help="Entry paths whose list lines are removed"
    )
    parser.add_argument("--prefix", help="Remove the archived lines containing this")
    parser.add_argument("--dry-run", action="store_true", help="Write nothing")
    args = parser.parse_args(argv)
    if bool(args.names) == (args.prefix is not None):
        parser.error("give either NAME arguments or --prefix")

    path = Path(args.list_file)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"[ERROR] cannot read {path}: {exc}", file=sys.stderr)
        return 1
    if args.prefix is not None:
        return _remove_prefix(path, text, args.prefix, args.dry_run)
    lines = text.splitlines()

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

    if _write(path, text, lines, args.dry_run):
        remaining = sum(1 for line in lines if line.startswith("- "))
        print(f"removed {removed} line(s), {remaining} entry line(s) remain")
    for name in missing:
        print(f"[WARN] not found in {path}: {name}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
