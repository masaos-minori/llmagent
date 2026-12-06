#!/usr/bin/env python3
"""tools/apply_audit_test_conversion_loop.py

Run the repeated conversion sequence for the Plan `auditsql003` test conversion in one pass:
restore the listed test files from the pre-conversion backup, apply the two conversion tools and
the import fix, then run the listed files once.

The backup is the source of truth for the pre-conversion state, so every listed file is restored
before the rules run: a rule must not run twice on already-converted text. A decision the rules
cannot make lives in the decisions JSON and is re-applied here after the rules, so a hand fix is not
lost by this restore.

Usage:
    python tools/apply_audit_test_conversion_loop.py [failing_list] [hand_fixed_list] [backup_dir]
    python tools/apply_audit_test_conversion_loop.py --hand-apply   # restore, convert, and decide the hand files only
    python tools/apply_audit_test_conversion_loop.py --no-decisions  # run the rules without the decisions
    python tools/apply_audit_test_conversion_loop.py --no-run       # stop after the snapshot, so a decision can be recorded

Exit codes: pytest's exit code, or the decisions tool's when a decision does not match.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

DEFAULT_LIST = "/tmp/opencode/failing_files.txt"
DEFAULT_HAND = "/tmp/opencode/hand_fixed.txt"
DEFAULT_BACKUP = "/tmp/opencode/backup_tests"
DEFAULT_DECISIONS = "/tmp/opencode/hand_decisions.json"
DEFAULT_SNAPSHOT = "/tmp/opencode/rule_output"

REPO_ROOT = Path(__file__).resolve().parent.parent


def _read_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    hand_apply = "--hand-apply" in argv
    no_decisions = "--no-decisions" in argv
    no_run = "--no-run" in argv
    argv = [
        arg for arg in argv if arg not in {"--hand-apply", "--no-decisions", "--no-run"}
    ]
    listing = Path(argv[0] if argv else DEFAULT_LIST)
    hand_fixed = Path(argv[1] if len(argv) > 1 else DEFAULT_HAND)
    backup = Path(argv[2] if len(argv) > 2 else DEFAULT_BACKUP)
    snapshot = Path(argv[3] if len(argv) > 3 else DEFAULT_SNAPSHOT)

    files = _read_lines(listing)
    hand = set(_read_lines(hand_fixed)) if hand_fixed.exists() else set()
    targets = sorted(hand) if hand_apply else files

    for relative in targets:
        # A hand-fixed file keeps its fixes: re-applying the rules on top of them is the failure
        # this restore-first order is meant to prevent, so the rules run on a hand file only when
        # this pass explicitly restores it from the backup first.
        source = backup / relative
        if source.is_file():
            (REPO_ROOT / relative).write_text(
                source.read_text(encoding="utf-8"), encoding="utf-8"
            )

    for command in (
        ["python", "tools/rename_audit_slot_tests.py", "--apply"],
        ["python", "tools/normalize_audit_capture_tests.py", "--apply"],
        ["ruff", "check", "--fix"],
    ):
        subprocess.run(["uv", "run", *command, *targets], cwd=REPO_ROOT, check=False)

    # Snapshot the rules' output for each target before a recorded decision is re-applied, so the
    # difference write_audit_hand_decisions.py records stays the rule output plus the hand fix.
    for relative in targets:
        target_dir = snapshot / Path(relative).parent
        target_dir.mkdir(parents=True, exist_ok=True)
        (snapshot / relative).write_text(
            (REPO_ROOT / relative).read_text(encoding="utf-8"), encoding="utf-8"
        )

    if not no_decisions:
        decision_code = subprocess.run(
            [
                "uv",
                "run",
                "python",
                "tools/apply_audit_hand_decisions.py",
                DEFAULT_DECISIONS,
                *targets,
            ],
            cwd=REPO_ROOT,
            check=False,
        ).returncode
        if decision_code:
            return decision_code
        # A decision can add a name the rules never saw, so the import pass runs again after the
        # decisions; the conversion rules themselves must not run twice on converted text.
        subprocess.run(
            [
                "uv",
                "run",
                "python",
                "tools/normalize_audit_capture_tests.py",
                "--apply",
                "--imports-only",
                *targets,
            ],
            cwd=REPO_ROOT,
            check=False,
        )
        subprocess.run(
            ["uv", "run", "ruff", "format", *targets],
            cwd=REPO_ROOT,
            check=False,
        )
        subprocess.run(
            ["uv", "run", "ruff", "check", "--fix", *targets],
            cwd=REPO_ROOT,
            check=False,
        )

    if hand_apply or no_run:
        return 0

    return subprocess.run(
        [
            "uv",
            "run",
            "pytest",
            *files,
            "-q",
            "-p",
            "no:cacheprovider",
            "-p",
            "no:randomly",
            "--tb=line",
        ],
        cwd=REPO_ROOT,
        check=False,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
