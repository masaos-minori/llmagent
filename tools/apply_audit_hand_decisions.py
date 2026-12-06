#!/usr/bin/env python3
"""tools/apply_audit_hand_decisions.py

Apply the per-file conversion decisions the rules in `normalize_audit_capture_tests.py` cannot make.

Each decision is one exact replacement in one test file, recorded as JSON so the decision survives
the loop's restore-from-backup step: a hand edit written straight into the file is lost the next
time the rules run on that file. A decision is applied only when its `old` text occurs exactly once,
so a wrong decision is reported rather than silently applied to the wrong place.

Decision JSON shape:

    {
      "tests/agent/test_tool_runner.py": [
        {"old": "...", "new": "...", "why": "..."}
      ]
    }

Usage:
    python tools/apply_audit_hand_decisions.py [decisions_json] [relative_paths...]

Without paths every file in the JSON is processed; with paths only those are.

Exit codes: 0 when every decision applied, 1 when any decision did not match.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DECISIONS = "/tmp/opencode/hand_decisions.json"


def apply_decisions(
    decisions: dict[str, list[dict[str, str]]], paths: list[str]
) -> int:
    """Apply each recorded decision; report every one that did not match exactly once."""
    failed = 0
    targets = paths or sorted(decisions)
    for relative in targets:
        entries = decisions.get(relative)
        if not entries:
            # A path passed by the loop is a conversion target, not necessarily a decided file; only a
            # decision recorded for a file that is no longer here is a problem.
            if not paths:
                print(f"{relative}: no decision recorded", file=sys.stderr)
                failed += 1
            continue
        path = REPO_ROOT / relative
        if not path.is_file():
            print(f"{relative}: file not found", file=sys.stderr)
            failed += 1
            continue
        text = path.read_text(encoding="utf-8")
        for entry in entries:
            old, new = entry["old"], entry["new"]
            if not old.strip():
                # A pair with nothing to find names no location, so it cannot be applied; the
                # recording tool has to express such a change as a block that can be located.
                print(
                    f"{relative}: decision has no target location, skipped ({entry.get('why', 'no reason')})",
                    file=sys.stderr,
                )
                failed += 1
                continue
            count = text.count(old)
            if count != 1:
                print(
                    f"{relative}: decision matches {count} times, expected 1 ({entry.get('why', 'no reason')})",
                    file=sys.stderr,
                )
                failed += 1
                continue
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decisions", nargs="?", default=DEFAULT_DECISIONS)
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args(argv)

    data = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
    return apply_decisions(data, args.paths)


if __name__ == "__main__":
    raise SystemExit(main())
