#!/usr/bin/env python3
"""Run detect_stale_references.py over the procedure documents generated for a plan.

Usage:
    uv run python tools/check_procedure_stale_references.py <plan> [--pattern GLOB]

Runs `tools/detect_stale_references.py` on every implementation procedure document
matching the plan's shared pass timestamp marker (or --pattern), in row order,
then prints a per-document summary. Exit code 1 if any document reports findings.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = re.compile(r"timestamp: (\d{8}-\d{6}) -->$")


def plan_timestamp(plan_path: Path) -> str | None:
    for line in plan_path.read_text(encoding="utf-8").splitlines():
        m = MARKER.search(line)
        if m:
            return m.group(1)
    return None


def main() -> int:
    args = sys.argv[1:]
    pattern = None
    if "--pattern" in args:
        i = args.index("--pattern")
        pattern = args[i + 1]
        args = args[:i] + args[i + 2 :]
    if not args:
        print(__doc__)
        return 2
    plan_path = ROOT / args[0]
    ts = plan_timestamp(plan_path)
    if not ts and not pattern:
        print(f"No pass timestamp marker in {plan_path}; use --pattern")
        return 2
    docs = sorted(
        Path(p)
        for p in (ROOT / "implementations").glob(pattern or f"{ts}_*.md")
        if "done" not in p.parts
    )
    failed = False
    for doc in docs:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "detect_stale_references.py"),
                str(doc),
            ],
            capture_output=True,
            text=True,
        )
        status = "OK" if result.returncode == 0 else "FINDINGS"
        print(f"{doc.name}: {status}")
        if result.returncode != 0:
            failed = True
            out = (result.stdout + result.stderr).strip()
            if out:
                print(out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
