"""tools/_validation_gate_coverage.py

The coverage choice of the full-mode gates of tools/run_validation_gates.py. The `pytest`
gate measures coverage of `scripts/` (`--cov=scripts`) so the `diff-cover` gate can read it,
and `diff-cover` only looks at changed lines of the covered sources. When no `scripts/` Python
file changed, the coverage data cannot produce a finding and the measurement is the larger part
of the run (measured on one host: 243 s without and 429 s with `--cov`), so the gates are
adapted before they run: `pytest` loses its coverage options and `diff-cover` is skipped.

`select_gates` stays a pure selection by path; the adaptation is a separate step applied by
the runner. Not a CLI; the entry module imports these names.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

from tools._validation_gate_defs import Gate

COVERAGE_AUTO = "auto"
COVERAGE_ALWAYS = "always"
COVERAGE_CHOICES = (COVERAGE_AUTO, COVERAGE_ALWAYS)

_PYTEST_GATE = "pytest"
_DIFF_COVER_GATE = "diff-cover"
_COVERAGE_ARGS = ("--cov=scripts", "--cov-report=")

SKIPPED_NOTE = (
    "coverage: no scripts/ Python file changed, so pytest ran without --cov and "
    "diff-cover was skipped (N/A); --coverage always runs both"
)


def touches_covered_sources(changed: Iterable[str]) -> bool:
    """Whether a changed path is a Python file under `scripts/`, the set diff-cover reads."""
    return any(path.startswith("scripts/") and path.endswith(".py") for path in changed)


def adapt_coverage(
    gates: list[Gate], changed: Iterable[str], coverage: str
) -> tuple[list[Gate], bool]:
    """Return the gates to run and whether the coverage measurement was left out.

    With `always`, or when a covered source changed, the gates are returned as given. Otherwise
    the first `pytest` command loses `--cov=scripts` and `--cov-report=`, and the `diff-cover`
    gate is dropped. The flag is true only when a `diff-cover` gate was dropped, so a fast-mode
    selection, which holds neither gate, reports nothing.
    """
    if coverage == COVERAGE_ALWAYS or touches_covered_sources(changed):
        return gates, False
    adapted: list[Gate] = []
    skipped = False
    for gate in gates:
        if gate.name == _DIFF_COVER_GATE:
            skipped = True
            continue
        if gate.name == _PYTEST_GATE:
            first, *rest = gate.command
            kept = tuple(arg for arg in first if arg not in _COVERAGE_ARGS)
            gate = replace(gate, command=(kept, *rest))
        adapted.append(gate)
    return adapted, skipped
