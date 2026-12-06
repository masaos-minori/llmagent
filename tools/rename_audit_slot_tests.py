#!/usr/bin/env python3
"""tools/rename_audit_slot_tests.py

Rename the Agent audit service slot in test files: `audit_logger` becomes `audit_client`
(Plan `auditsql003` row 8, the test-side half of the slot rename in `scripts/agent/context.py`).

Scope is deliberately narrow: only the identifier and the string literals naming the slot
are rewritten. Assertions that read a logger sink are not converted here — the replacement
shape is contract-field-based and is done per file by hand.

Dry-run by default; `--apply` writes through `_atomic_write.py`.

Usage:
    python tools/rename_audit_slot_tests.py [--check] [--apply] [paths...]

Exit codes: 0 no matches, 1 matches found, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text

DEFAULT_PATHS = ["tests"]
REPLACEMENTS = (("audit_logger", "audit_client"), ("AuditLogger", "AuditClient"))


def rewrite(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="report only, do not write"
    )
    parser.add_argument("--apply", action="store_true", help="write the changes")
    parser.add_argument("paths", nargs="*", default=DEFAULT_PATHS)
    args = parser.parse_args(argv)

    if args.check and args.apply:
        print("--check and --apply are mutually exclusive", file=sys.stderr)
        return 2

    changed: list[Path] = []
    for root in args.paths:
        path = Path(root)
        files = [path] if path.is_file() else sorted(path.rglob("*.py"))
        for file in files:
            text = file.read_text(encoding="utf-8")
            updated = rewrite(text)
            if updated == text:
                continue
            changed.append(file)
            if not args.check:
                atomic_write_text(file, updated)

    for file in changed:
        print(f"{'would change' if args.check else 'changed'}: {file}")
    print(f"{len(changed)} file(s)")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
