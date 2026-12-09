#!/usr/bin/env python3
"""Insert the routing-journal companion assertion beside each sidecar-reader pin in a test file.

For every `assert _error_reasons(failed_dir, [...]) == [...]` pin, adds the matching
`assert _journal_reasons(failed_dir.parent, [...]) == [...]` assertion, so the append-only routing
journal is pinned to record the same failure reason as the `.error.json` sidecar for the same file.
The sidecar reader `_error_reasons` itself is left unchanged, and the journal reader `_journal_reasons`
is inserted once after it. Idempotent: a pin that already has its mirror is left alone.

The journal root is `failed_dir.parent`, because `failed_dir` is the test's `tmp_path / "failed"` and the
journal is the file `FileRouter` derives from `self._chunk_dir.parent`, so the root is the test's
`tmp_path` without needing it as an argument.

Usage:
    python tools/append_journal_assertions.py <test-file> [--dry-run]

Exit codes: 0 changes applied, 1 no matching pin, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import add_dry_run_argument, atomic_write_text, print_dry_run

HELPER = '''


def _journal_reasons(root: Path, stems: list[str]) -> list[str]:
    """Read the failure_reason the routing journal recorded for each stem, in the order given."""
    entries = [
        orjson.loads(line)
        for line in (root / "journal.jsonl").read_bytes().splitlines()
        if line
    ]
    return [
        str(entry["failure_reason"])
        for stem in stems
        for entry in entries
        if Path(str(entry["source"])).stem == stem
    ]
'''

_ASSERT = re.compile(
    r"^(?P<indent>\s+)assert _error_reasons\(failed_dir, (?P<stems>\[[^\]]*\])\) == "
    r"(?P<expected>.*)$"
)


def _mirror(line: str) -> str:
    return line.replace(
        "_error_reasons(failed_dir,", "_journal_reasons(failed_dir.parent,"
    )


def rewrite(text: str) -> tuple[str, int]:
    """Return the rewritten text and the number of pins that gained a mirror assertion."""
    if "_journal_reasons" not in text:
        position = text.index("def _error_reasons(")
        anchor = "for stem in stems\n    ]\n"
        end = text.index(anchor, position) + len(anchor)
        text = text[:end] + HELPER + text[end:]

    lines = text.splitlines(keepends=True)
    out: list[str] = []
    added = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        match = _ASSERT.match(line.rstrip("\n"))
        if not match:
            out.append(line)
            index += 1
            continue

        group = [line]
        if not (
            match.group("expected").startswith("[")
            and match.group("expected").endswith("]")
        ):
            # Multi-line expected value: read through the closing bracket.
            cursor = index + 1
            while cursor < len(lines):
                group.append(lines[cursor])
                if lines[cursor].rstrip().endswith("]"):
                    break
                cursor += 1

        mirror = [_mirror(entry) for entry in group]
        following = lines[index + len(group) : index + len(group) + len(mirror)]
        if following == mirror:
            # Already mirrored, so a repeated run changes nothing.
            out.extend(group)
            index += len(group)
            continue

        out.extend(group)
        out.extend(mirror)
        added += 1
        index += len(group)
    return "".join(out), added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="test file to rewrite")
    add_dry_run_argument(parser)
    args = parser.parse_args(argv)

    path = Path(args.path)
    if not path.is_file():
        print(f"not a file: {path}")
        return 2

    before = path.read_text(encoding="utf-8")
    after, added = rewrite(before)
    if added == 0:
        print(f"{path}: no matching pin")
        return 1

    if args.dry_run:
        print_dry_run(path, before, after)
        return 0

    atomic_write_text(path, after)
    print(f"{path}: {added} journal assertion(s) added")
    return 0


if __name__ == "__main__":
    sys.exit(main())
