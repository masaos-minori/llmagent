#!/usr/bin/env python3
"""tools/_stepmap_delete_measurement.py - Cycle measurement for Delete-row Plans.

Runs `propose` from `tools/propose_step_mapping.py` over every `plans/done/` Plan that
carries at least one target row whose Change Responsibility starts with `Delete`, and
prints one verdict-summary line per Plan plus a total line. Read-only; output is meant
to be stored outside the repository tree (e.g. under `/tmp/opencode`). Private helper
for the stepmap001 before/after measurement (Plan REQ-007), not a tool in the inventory.

Usage:
    python tools/_stepmap_delete_measurement.py [--root DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._workitem_markdown import target_rows
from tools.propose_step_mapping import ProposalError, propose


def _summary(plan_file: Path, root: Path) -> str:
    """The `mapped/unmapped/uncertain/gaps` counts of one Plan, or the error line."""
    try:
        proposal = propose(plan_file, root)
    except ProposalError as exc:
        return f"ERROR {exc}"
    counts = {
        verdict: sum(1 for item in proposal.steps if item.verdict == verdict)
        for verdict in ("mapped", "unmapped", "uncertain")
    }
    return (
        " ".join(f"{verdict}={count}" for verdict, count in counts.items())
        + f" gaps={len(proposal.gaps)}"
    )


def main(argv: list[str] | None = None) -> int:
    """Print one summary line per Delete-row Plan in `plans/done/`, then the total."""
    parser = argparse.ArgumentParser(
        description="Measure step mapping over Delete-row archived Plans"
    )
    parser.add_argument(
        "--root", default=".", help="repository root (plans/done/, implementations/)"
    )
    args = parser.parse_args(argv)
    root = Path(args.root)
    total = 0
    for plan_file in sorted((root / "plans" / "done").glob("*.md")):
        rows = target_rows(plan_file.read_text(encoding="utf-8"))
        if not any(row.responsibility.strip().startswith("Delete") for row in rows):
            continue
        total += 1
        print(f"plan {plan_file.name} | {_summary(plan_file, root)}")
    print(f"total plans={total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
