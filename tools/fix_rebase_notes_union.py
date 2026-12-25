#!/usr/bin/env python3
"""tools/fix_rebase_notes_union.py - Resolves workitem Execution Status rebase conflicts by union.

Applies to the rebase conflicts produced when two sessions record the same
Execution Status row: the remote (ours, the rebase base) side carries the row as
pushed, the incoming side carries this session's Notes additions. For each
conflicted block that is a single table row:

- Status must match on both sides, otherwise the file is refused.
- Started/Completed: the non-empty value wins; when both sides have a stamp, the
  larger (earlier-recorded) stamp is kept.
- Notes: remote Notes first, then the incoming Notes, joined by " | ".

Files without conflicts are left untouched. Run from the repository root while a
rebase is in progress.

Usage:
    python tools/fix_rebase_notes_union.py FILE [FILE...]
    python tools/fix_rebase_notes_union.py --conflicted   # files git reports as UU

Exit codes: 0 when every conflicted file resolved, 1 when any file was refused.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROW = re.compile(
    r"^\| (?P<step>[1-9]\d*|—) \| (?P<desc>[^|]*) \| (?P<status>[^|]*) \| (?P<started>[^|]*) \| (?P<completed>[^|]*) \|(?P<notes>.*)\|$"
)


def pick(a: str, b: str) -> str:
    a, b = a.strip(), b.strip()
    if not a or a == "—":
        return b
    if not b or b == "—":
        return a
    return max(a, b)


def resolve_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "<<<<<<<" not in text:
        return True
    out_lines: list[str] = []
    lines = text.splitlines(keepends=True)
    i = 0
    resolved_any = False
    while i < len(lines):
        line = lines[i]
        if not line.startswith("<<<<<<<"):
            out_lines.append(line)
            i += 1
            continue
        side_a: list[str] = []
        j = i + 1
        while j < len(lines) and not lines[j].startswith("======="):
            side_a.append(lines[j])
            j += 1
        side_b: list[str] = []
        j += 1
        while j < len(lines) and not lines[j].startswith(">>>>>>>"):
            side_b.append(lines[j])
            j += 1
        if len(side_a) == 1 and len(side_b) == 1:
            ma, mb = (
                ROW.match(side_a[0].rstrip("\n")),
                ROW.match(side_b[0].rstrip("\n")),
            )
            if ma and mb:
                if ma.group("step") != mb.group("step"):
                    print(
                        f"refused {path}: step differs ({ma.group('step')} vs {mb.group('step')})"
                    )
                    return False
                if ma.group("status") != mb.group("status"):
                    print(
                        f"refused {path}: status differs ({ma.group('status')!r} vs {mb.group('status')!r})"
                    )
                    return False
                na, nb = ma.group("notes").strip(), mb.group("notes").strip()
                notes = " | ".join(x for x in (na, nb) if x)
                row = "| {sp} | {d} | {s} | {st} | {c} |{n} |\n".format(
                    sp=ma.group("step"),
                    d=ma.group("desc"),
                    s=ma.group("status"),
                    st=pick(ma.group("started"), mb.group("started")),
                    c=pick(ma.group("completed"), mb.group("completed")),
                    n=(" " + notes) if notes else "",
                )
                out_lines.append(row)
                resolved_any = True
                i = j + 1
                continue
        print(f"refused {path}: non-row or non-single-line conflict block")
        return False
    path.write_text("".join(out_lines), encoding="utf-8")
    print(f"resolved {path}" if resolved_any else f"left untouched {path}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="conflicted workitem files")
    parser.add_argument(
        "--conflicted",
        action="store_true",
        help="take the files git reports as unmerged",
    )
    args = parser.parse_args()
    paths = [Path(p) for p in args.files]
    if args.conflicted:
        proc = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=U"],
            capture_output=True,
            text=True,
        )
        paths += [Path(p) for p in proc.stdout.splitlines()]
    if not paths:
        print("no files given")
        return 2
    ok = all(resolve_file(p) for p in paths)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
