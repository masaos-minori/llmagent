"""select_cycle_tests.py — Decide one implementation cycle's pytest scope from the change set.

Plan `20261214-072327_testsel001_impact-selected-cycle-tests` (Issue
`20261213-200827_testsel001_impact-selected-cycle-tests`): one command decides the cycle's test
scope instead of prose rules, so a cycle that changes one leaf module waits seconds instead of a
near-full run. It reads the working-tree change set, applies the freshness rule to the trace
database, escalates when a changed path is invisible to testmon, and delegates the chosen pytest
command with no shell.

Paths under `issues/`, `plans/`, and `implementations/` are ignored first; when nothing else
changed, the tool reports `no test required` and runs nothing.

Three rule groups, in the order they are applied:

1. Freshness (D4): `.testmondata` missing or older than `--max-age-hours` (default 24) runs the
   filtered full suite with `--testmon` added, so the run also rebuilds the database.
2. Escalation (D3): a changed path in the blind-input set (a directory testmon cannot see, or a
   non-Python file a test reads), a path under `scripts/mcp_servers/` (a test can run that code in
   a spawned interpreter), or a Python path outside `scripts/`, `tests/`, and `tools/`, which are
   the sets the tests mirror, runs the filtered full suite.
3. Otherwise the selection run: `--testmon-forceselect`, serial, because xdist is verified for
   testmon only in the build path and selections are seconds.

The `-m` filter is the documented filtered full suite of `rules/toolchain.md` section 6 and is
never redefined here, because selection counts depend on the filter the database was built with.
Plain `--testmon` cannot be used with `-m` (it is deactivated by the marker), so `--testmon` only
appears on a rebuild run, and every run that must select uses `--testmon-forceselect`.

A selected run that collects nothing is never a pass (D5): the tool detects an empty selection
with a cheap collect-only pass before delegating, and runs the filtered full suite once and reports
that as the reason. Detection cannot use pytest's exit code 5, because the testmon plugin remaps it
to 0 whenever it deselected anything, so a blind-config selection exits 0 (recorded as a deviation
in the procedure's Notes).

The decision core is pure over (changed paths, database age) so the unit tests stand in for the
testmon call and the database age; the delegation is one thin call. The decision path reads the
database state and never writes it; only a delegated run writes it.

Exit codes: 0 pass, 1 findings (the delegated run reported failures, or a selected run collected
nothing and the guard run is what the tool reports), 2 usage or environment error, and a delegated
pytest exit code other than 0/1 maps to 2. Standard library only.

Usage:
    python tools/select_cycle_tests.py [--base HEAD] [--max-age-hours 24] [--dry-run]
"""

from __future__ import annotations

import argparse
import subprocess  # nosec B404 — pytest is a trusted local CLI, argv is a fixed list
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePath

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, REPO_ROOT, run_git

# The documented filtered full suite filter (rules/toolchain.md section 6), kept identical so the
# decision never redefines the filter the database was built with.
MARKER_FILTER = "not integration and not production_paths_allowed and not repo_scan and not benchmark"

# D4 default. The owner can change the bound without moving a file or symbol.
DEFAULT_MAX_AGE_HOURS = 24.0

# D3: directories whose files testmon cannot see because tests read them at runtime.
BLIND_DIRS = frozenset(
    {
        "config",
        "templates",
        "schemas",
        "deploy",
        "docs",
        "skills",
        "rules",
        "prompts",
        ".github",
    }
)
BLIND_SUFFIXES = frozenset({".toml", ".md", ".json", ".sql"})

# D3: the Python sets the tests mirror (rules/toolchain.md section 6, tests/tools by convention),
# so a Python path elsewhere is unrecognized and defaults to the filtered full suite.
TRACKED_PYTHON_DIRS = frozenset({"scripts", "tests", "tools"})

# D3: code a test can run in a spawned interpreter, which testmon does not track.
SPAWNED_DIR = "scripts/mcp_servers"

# pytest's summary line for an empty collection, in either form: collected-only or nothing ran.
NO_TESTS_COLLECTED_LINE = "no tests collected"
NO_TESTS_RAN_LINE = "no tests ran"

# Work-item documents never change what a test sees (tests that read them are `repo_scan`, which the
# delegated filter deselects), so they are left out of the scope decision.
WORKITEM_DIRS = frozenset({"issues", "plans", "implementations"})

# The rule names the reason string prints for each choice.
RULE_WORKITEM_ONLY = "work-item paths only"
RULE_FRESHNESS = "database freshness"
RULE_BLIND_INPUT = "blind-input set"
RULE_SPAWNED_INTERPRETER = "spawned-interpreter set"
RULE_UNRECOGNIZED_PATH = "unrecognized-path default"
RULE_EMPTY_SELECTION = "empty-selection guard"
RULE_TRACKED_PYTHON = "testmon-tracked python"

# Scopes the decision can choose.
SCOPE_SELECTED = "selected"
SCOPE_FULL = "full"
SCOPE_NONE = "none"

# (argv, cwd) -> (exit code, stdout); replaced by tests with a fake runner (no real subprocess).
Runner = Callable[[list[str], Path], tuple[int, str]]


@dataclass(frozen=True)
class Decision:
    """One scope choice: the pytest argv to delegate, the scope name, and the reason for it."""

    argv: list[str]
    scope: str
    reason: str


def classify_path(path: str) -> str:
    """The rule name that decides the scope for one changed path."""
    pure = PurePath(path)
    top = pure.parts[0] if pure.parts else ""
    if top in BLIND_DIRS or pure.suffix in BLIND_SUFFIXES:
        return RULE_BLIND_INPUT
    if path.startswith(f"{SPAWNED_DIR}/"):
        return RULE_SPAWNED_INTERPRETER
    if pure.suffix == ".py":
        return (
            RULE_TRACKED_PYTHON
            if top in TRACKED_PYTHON_DIRS
            else RULE_UNRECOGNIZED_PATH
        )
    # A non-Python path outside the named blind set is still invisible to testmon, so it takes the
    # same default as an unrecognized Python path (deviation recorded in the procedure's Notes).
    return RULE_UNRECOGNIZED_PATH


def build_selected_argv(python: str) -> list[str]:
    """Fixed argv of the serial selection run: testmon selects, no `-n`, the documented filter."""
    return [
        python,
        "-m",
        "pytest",
        "tests/",
        "--testmon-forceselect",
        "-m",
        MARKER_FILTER,
    ]


def build_full_argv(python: str, rebuild: bool) -> list[str]:
    """Fixed argv of the filtered full suite, the same `-m` filter the database was built with."""
    argv = [python, "-m", "pytest", "tests/", "-n", "logical", "-m", MARKER_FILTER]
    if rebuild:
        argv.append("--testmon")
    return argv


def build_detect_argv(python: str) -> list[str]:
    """The cheap collect-only pass that detects an empty selection before the guard runs."""
    return build_selected_argv(python) + ["--collect-only"]


def detect_empty_selection(stdout: str) -> bool:
    """pytest's empty-collection summary line is the guard's detector, not its exit code."""
    return NO_TESTS_COLLECTED_LINE in stdout or NO_TESTS_RAN_LINE in stdout


def empty_selection_reason() -> str:
    """The reported reason when a selected run collected nothing (D5)."""
    return (
        f"{RULE_EMPTY_SELECTION}: the selected run collected no tests, so the filtered full suite "
        "runs once and rebuilds the database, and an empty selection is never a pass"
    )


def database_age_hours(db_path: Path, now: float) -> float | None:
    """The trace database's age in hours, or None when the file is missing."""
    try:
        mtime = db_path.stat().st_mtime
    except OSError:
        return None
    return (now - mtime) / 3600.0


def decide(
    changed_paths: Sequence[str], db_age_hours: float | None, max_age_hours: float
) -> Decision:
    """The pure scope decision over trusted inputs (validated only at the CLI boundary, D2)."""
    python = sys.executable
    relevant = [
        path for path in changed_paths if PurePath(path).parts[0] not in WORKITEM_DIRS
    ]
    if changed_paths and not relevant:
        reason = (
            f"{RULE_WORKITEM_ONLY}: no test required, so nothing is executed "
            "(this is not a passed test run)"
        )
        return Decision([], SCOPE_NONE, reason)

    if db_age_hours is None or db_age_hours > max_age_hours:
        state = "missing" if db_age_hours is None else f"{db_age_hours:.1f} h old"
        reason = (
            f"{RULE_FRESHNESS}: trace database {state} (bound {max_age_hours:g} h), so the "
            "filtered full suite runs and rebuilds the database"
        )
        return Decision(build_full_argv(python, rebuild=True), SCOPE_FULL, reason)

    escalated = [
        path for path in relevant if classify_path(path) != RULE_TRACKED_PYTHON
    ]
    if escalated:
        rules = sorted({classify_path(path) for path in escalated})
        reason = (
            f"{', '.join(rules)}: {', '.join(sorted(escalated))} is not visible to testmon, "
            "so the filtered full suite runs"
        )
        return Decision(build_full_argv(python, rebuild=False), SCOPE_FULL, reason)

    reason = (
        f"{RULE_TRACKED_PYTHON}: every changed path is Python under "
        f"{', '.join(sorted(TRACKED_PYTHON_DIRS))}, so the selection run decides the scope"
    )
    return Decision(build_selected_argv(python), SCOPE_SELECTED, reason)


def change_set(base: str) -> list[str]:
    """Repository-relative changed paths: staged plus unstaged against `base`, plus untracked."""
    tracked = run_git("diff", "--name-only", base, cwd=REPO_ROOT).stdout.split()
    untracked = run_git(
        "ls-files", "--others", "--exclude-standard", cwd=REPO_ROOT
    ).stdout.split()
    return sorted(set(tracked) | set(untracked))


def map_exit(code: int) -> int:
    """pytest's exit code mapped to the tool convention; anything other than 0/1 is an error."""
    if code == 0:
        return EXIT_OK
    if code == 1:
        return EXIT_FINDINGS
    return EXIT_ERROR


def _subprocess_runner(argv: list[str], cwd: Path) -> tuple[int, str]:
    # nosec B603 — fixed argv, no shell. stdout is kept so the guard can read the summary line.
    result = subprocess.run(  # nosec B603 — fixed argv from sys.executable and pytest, no shell, no user input
        argv, cwd=cwd, check=False, capture_output=True, text=True
    )
    print(result.stdout, end="")
    print(result.stderr, end="")
    return result.returncode, result.stdout


runner: Runner = _subprocess_runner


def print_decision(decision: Decision) -> None:
    """The cycle record: the scope chosen, the reason for it, and the command delegated."""
    print(f"scope: {decision.scope}")
    print(f"reason: {decision.reason}")
    if decision.argv:
        print(f"command: {' '.join(decision.argv)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else None
    )
    parser.add_argument(
        "--base",
        default="HEAD",
        help="git ref the change set is compared against (default HEAD)",
    )
    parser.add_argument(
        "--max-age-hours",
        type=float,
        default=DEFAULT_MAX_AGE_HOURS,
        help=f"trace database age bound (default {DEFAULT_MAX_AGE_HOURS:g} h)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="print the decision without delegating"
    )
    args = parser.parse_args(argv)

    if args.max_age_hours <= 0:
        print("--max-age-hours must be positive", file=sys.stderr)
        return EXIT_ERROR

    decision = decide(
        change_set(args.base),
        database_age_hours(REPO_ROOT / ".testmondata", time.time()),
        args.max_age_hours,
    )
    print_decision(decision)
    if args.dry_run or decision.scope == SCOPE_NONE:
        return EXIT_OK

    python = sys.executable
    if decision.scope == SCOPE_SELECTED:
        # D5: detect an empty selection before delegating, because the plugin remaps exit 5 to 0.
        code, stdout = runner(build_detect_argv(python), REPO_ROOT)
        if detect_empty_selection(stdout):
            print_decision(
                Decision(
                    build_full_argv(python, rebuild=True),
                    SCOPE_FULL,
                    empty_selection_reason(),
                )
            )
            guard_code, _ = runner(build_full_argv(python, rebuild=True), REPO_ROOT)
            return map_exit(guard_code)

    code, _ = runner(decision.argv, REPO_ROOT)
    return map_exit(code)


if __name__ == "__main__":
    sys.exit(main())
