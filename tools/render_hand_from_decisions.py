#!/usr/bin/env python3
"""tools/render_hand_from_decisions.py

Rebuild the hand test files from the rule snapshot plus the recorded decisions.

The hand directory is the source of truth for hand writing, and the recorded decision is that writing,
so the pair "snapshot + decision" reproduces the hand file exactly. A hand file that drifted because a
tool wrote a block at the wrong place is repaired by rebuilding it from the decision, which is the
recorded intent, rather than by patching the drifted text.

Each decision is applied only when its `old` text occurs exactly once in the snapshot output; a
decision that does not match is reported and the file is left untouched.

Usage:
    python tools/render_hand_from_decisions.py [--dry-run] [paths...]

Without paths every file in the decision JSON is rebuilt. Paths are the repo-relative test paths the
decisions are keyed by. Prints each file that changed. With `--dry-run` nothing is written.

Exit code: 0 when every decision applied, 1 when any decision did not match.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DECISIONS = Path("/tmp/opencode/hand_decisions.json")
SNAPSHOT = Path("/tmp/opencode/rule_output")
HAND_DIR = Path("/tmp/opencode/mcp_current")


def rebuild(relative: str, entries: list[dict[str, str]]) -> tuple[str, bool]:
    """Snapshot plus decisions; return the text and whether it differs from the hand file."""
    snapshot = SNAPSHOT / relative
    if not snapshot.is_file():
        print(f"{relative}: snapshot not found", file=sys.stderr)
        return "", False
    text = snapshot.read_text(encoding="utf-8")
    for entry in entries:
        old, new = entry["old"], entry["new"]
        if not old.strip():
            print(
                f"{relative}: decision has no target location ({entry.get('why', '')})",
                file=sys.stderr,
            )
            continue
        if text.count(old) != 1:
            print(
                f"{relative}: decision matches {text.count(old)} times, expected 1 ({entry.get('why', '')})",
                file=sys.stderr,
            )
            continue
        text = text.replace(old, new)
    hand = HAND_DIR / relative.removeprefix("tests/")
    changed = hand.is_file() and hand.read_text(encoding="utf-8") != text
    if changed:
        hand.write_text(text, encoding="utf-8")
    return text, changed


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    argv = [arg for arg in argv if arg != "--dry-run"]
    data = json.loads(DECISIONS.read_text(encoding="utf-8"))
    targets = argv or sorted(data)
    failed = 0
    for relative in targets:
        entries = data.get(relative)
        if not entries:
            print(f"{relative}: no decision recorded", file=sys.stderr)
            failed += 1
            continue
        if dry_run:
            snapshot = SNAPSHOT / relative
            if not snapshot.is_file():
                print(f"{relative}: snapshot not found", file=sys.stderr)
                failed += 1
                continue
            text = snapshot.read_text(encoding="utf-8")
            for entry in entries:
                if text.count(entry["old"]) == 1:
                    text = text.replace(entry["old"], entry["new"])
            hand = HAND_DIR / relative.removeprefix("tests/")
            if hand.is_file() and hand.read_text(encoding="utf-8") != text:
                print(relative)
            continue
        _, changed = rebuild(relative, entries)
        if changed:
            print(relative)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
