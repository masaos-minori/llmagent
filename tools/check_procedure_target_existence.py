#!/usr/bin/env python3
"""check_procedure_target_existence.py — Report whether each implementation procedure's
declared target file and companion test files exist in the working tree.

Adversarial verification aid for `templates/implementation-procedure.md` claims: a
procedure names a target file and its companion tests, each either existing or marked
`(new)`. This tool compares those claims against the filesystem and prints one line per
claim, so a reviewer can see a procedure that names a file as new when it already exists,
or names an existing file that is absent. Read-only: no network, writes nothing.

Usage:
    uv run python tools/check_procedure_target_existence.py [glob ...]

Defaults to the implementation procedures in `implementations/`.

Exit codes: 0 completed (findings are reported, not encoded in the exit code), 1 no
document matched, 2 usage error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

TARGET_RE = re.compile(r"^### Target file\n(?P<path>[^\n]+)", re.MULTILINE)
COMPANION_HEADING = "### Companion test files"
BULLET_RE = re.compile(r"^- (?P<path>[^\n]+)", re.MULTILINE)
NEW_MARK = "(new)"
PATH_RE = re.compile(r"`([^`]+)`")


def _claim(line: str) -> tuple[str, bool] | None:
    """Return the claimed path and its `(new)` mark from one claim line.

    A `(new)` mark is read only on the same line as the path, so a symbol marked
    `(new)` elsewhere in the section is not read as a claim about the file.
    """
    match = PATH_RE.search(line)
    if not match:
        return None
    return match.group(1), NEW_MARK in line


def _report(label: str, line: str) -> str | None:
    claim = _claim(line)
    if claim is None:
        return None
    path, claimed_new = claim
    exists = (REPO_ROOT / path).exists()
    flag = "OK" if exists != claimed_new else "MISMATCH"
    return f"  {label:<6}{path}: exists={exists} claimed_new={claimed_new} {flag}"


def check(doc: Path) -> list[str]:
    text = doc.read_text(encoding="utf-8")
    lines: list[str] = []
    target = TARGET_RE.search(text)
    if target:
        found = _report("target", target.group("path"))
        if found:
            lines.append(found)
    start = text.find(COMPANION_HEADING)
    if start != -1:
        end = text.find("\n## ", start)
        section = text[start:] if end == -1 else text[start:end]
        for match in BULLET_RE.finditer(section):
            found = _report("test", match.group("path"))
            if found:
                lines.append(found)
    return lines


def main(argv: list[str]) -> int:
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    patterns = argv[1:] or ["implementations/*.md"]
    docs: list[Path] = []
    for pattern in patterns:
        docs.extend(sorted(REPO_ROOT.glob(pattern)))
    if not docs:
        print("No procedure documents matched.")
        return 1
    for doc in docs:
        lines = check(doc)
        if not lines:
            continue
        print(f"{doc.name}")
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
