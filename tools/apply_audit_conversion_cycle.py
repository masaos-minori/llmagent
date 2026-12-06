#!/usr/bin/env python3
"""tools/apply_audit_conversion_cycle.py

Run the repeated cycle for a hand-converted test file in one pass: sync the hand file into the repo
path, re-record its decisions against the current rule snapshot, run the conversion loop, then run
pytest on the same file list.

The cycle is needed because a rule change invalidates the decisions recorded for a hand file: the
decision is the difference between the snapshot and the hand file, so the snapshot must be refreshed
by the loop's rules pass before the hand content is recorded, and the hand content must be in the
repo path for the recorder to see it.

The hand directory is the source of truth for hand writing; the repo path is the working copy the
loop writes, so the hand file is copied in before recording and the same content is copied back
after pytest, keeping both in sync. The loop is called with the MCP backup directory so every listed
file is restored to its pre-conversion state before the rules run.

Usage:
    python tools/apply_audit_conversion_cycle.py [listing] [pytest_args...]

Exit code: pytest's.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIST = "/tmp/opencode/mismatch.txt"
DEFAULT_HAND = "/tmp/opencode/hand_fixed.txt"
HAND_DIR = Path("/tmp/opencode/mcp_current")
DECISIONS = "/tmp/opencode/hand_decisions.json"
SNAPSHOT = "/tmp/opencode/rule_output"
# The pre-conversion state for the MCP test files. The loop restores every listed file from here, so
# a rule must not run twice on already-converted text.
MCP_BACKUP = "/tmp/opencode/mcp_backup_clean"


def _read_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    listing = Path(argv[0]) if argv else Path(DEFAULT_LIST)
    pytest_args = argv[1:] or [
        "-q",
        "-p",
        "no:cacheprovider",
        "-p",
        "no:randomly",
        "--tb=line",
        "-p",
        "no:perf",
    ]
    paths = _read_lines(listing)

    for relative in paths:
        hand = HAND_DIR / relative.removeprefix("tests/")
        target = REPO_ROOT / relative
        if not hand.is_file():
            print(f"{relative}: hand file missing", file=sys.stderr)
            return 1
        target.write_text(hand.read_text(encoding="utf-8"), encoding="utf-8")

    subprocess.run(
        [
            "uv",
            "run",
            "python",
            "tools/write_audit_hand_decisions.py",
            SNAPSHOT,
            DECISIONS,
            *paths,
        ],
        cwd=REPO_ROOT,
        check=False,
    )
    subprocess.run(
        [
            "uv",
            "run",
            "python",
            "tools/apply_audit_test_conversion_loop.py",
            str(listing),
            DEFAULT_HAND,
            MCP_BACKUP,
        ],
        cwd=REPO_ROOT,
        check=False,
    )
    code = subprocess.run(["uv", "run", "pytest", *paths, *pytest_args], cwd=REPO_ROOT)

    # Keep the hand directory equal to what pytest ran, so the next cycle records the same content.
    for relative in paths:
        hand = HAND_DIR / relative.removeprefix("tests/")
        source = REPO_ROOT / relative
        if source.is_file():
            hand.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return code.returncode


if __name__ == "__main__":
    raise SystemExit(main())
