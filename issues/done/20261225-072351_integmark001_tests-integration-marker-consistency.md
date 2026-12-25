# tests/integration marker consistency

## Priority
Medium

## Summary
Half of the `tests/integration/` modules carry no `integration` marker. Three of the unmarked files start real subprocesses, contradicting the marker's documented definition, and run inside the filtered local suite. Bring every module in the directory into agreement with the marker definition: mark it, or record the exception.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-003; Task T-002). The marker is defined at `pyproject.toml:149` as "integration tests that start real subprocesses (deselect with `-m 'not integration'`)". `rg -l 'pytest.mark.integration' tests/integration | wc -l` reports 12 of 24 test modules marked; 12 carry no marker (`grep -c 'pytest.mark.integration' tests/integration/*.py` zero-count files). Of the unmarked files, three use subprocess spawning (per-file `rg -c 'subprocess|Popen'`): `tests/integration/test_agent_integration.py` (6), `tests/integration/test_mcp_transport_crash.py` (16), `tests/integration/test_production_security_regression.py` (14); they collect 17 tests (`uv run pytest tests/integration/test_agent_integration.py tests/integration/test_mcp_transport_crash.py tests/integration/test_production_security_regression.py --collect-only -q` → `17 tests collected`), and those 17 run in the documented filtered selection because they are unmarked. The other nine unmarked files spawn no subprocess (`rg -c 'subprocess|Popen'` reports 0) and run like unit tests. CI runs everything unfiltered (`.github/workflows/ci.yml:95` `uv run pytest -v -n logical --cov=scripts --cov-report= --junitxml=report.xml tests/`), so deselecting a file locally does not remove it from CI. The frozen `taudit002` Plan's Assumptions already records the marker absence for two of these modules without changing it.

## Problem
The `-m` filter is the repository's documented selection policy. A file that starts real subprocesses but is not marked makes the filter untruthful: `-m "not integration"` is documented to deselect subprocess tests, yet 17 such tests remain selected in every local filtered run. The unmarked subprocess-free files blur the directory contract in the other direction: `tests/integration/` implies subprocess-boundary tests, but nine of its modules test in-process behavior.

## Reason for Change
The marker population is now exactly measured, and the open `taudit001` Plan (marker normalization for `repo_scan`) shows the repository is actively consolidating marker semantics; leaving the `integration` family inconsistent while normalizing `repo_scan` leaves the same policy half-true.

## Implementation Intent
For each of the 12 unmarked files, decide from measured subprocess use: add the `integration` marker to the three files that start real subprocesses, and for the nine that do not, either keep them unmarked with a recorded exception (the directory holds cross-layer in-process integration pins) or reclassify them. A recorded exception lands in `rules/toolchain.md` section 6 (the marker-boundary note) or `docs/00_governance/governance_03_issue-and-uncertainty-management.md`. No marker is added or removed without a per-file measurement in the Plan.

## Target Files or Areas
- `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_production_security_regression.py` (marker candidates)
- The nine other unmarked `tests/integration/` modules (exception candidates, no marker)
- `rules/toolchain.md` section 6 or `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (where the decision is recorded)

## Required Changes
- Re-measure per-file subprocess use at the implementation HEAD and list each file with its measured verdict.
- Add `@pytest.mark.integration` (module-level or per-def as the file's style dictates) to every file confirmed to start real subprocesses.
- Record the exception decision for each remaining unmarked file in the chosen home.
- Re-run the collect-only denominators before and after and record the deselection delta.

## Constraints
- Adding the marker deselects those tests from local filtered runs; the CI job (which runs unfiltered) still executes them, so no coverage is lost in CI — the Plan must state the local-run change explicitly.
- `rules/toolchain.md` section 6 marker lines are owned by the frozen `taudit001` Plan; if the decision lands there, coordinate the target-row overlap (overlap-check with `tools/check_plan_target_overlaps.py`) or record in `governance_03` instead.
- No production or conftest behavior change; marker and documentation edits only.

## Acceptance Criteria
- `grep -c 'pytest.mark.integration' tests/integration/test_*.py` reports a non-zero count for every subprocess-starting file.
- `uv run pytest tests/ --collect-only -q -m "not integration"` deselection count moves by exactly the measured delta of newly marked defs (expected `+17` if the three files are marked), recorded before/after.
- The filtered full suite and the unfiltered collect-only denominators are recorded and green.
- Every unmarked file's exception (if kept) is named in the chosen home document.

## Testing Expectations
No new test module. Regression: the filtered full-suite run, `--collect-only -q` denominators before/after, and per-file runs of the three marked modules with `-m integration` to prove the marker applies (`uv run pytest tests/integration/test_mcp_transport_crash.py -m integration --collect-only -q`).

## Documentation Impact
One decision entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (or the `rules/toolchain.md` section 6 note if the overlap with `taudit001` is cleared): which files are subprocess-marked and why the rest stay unmarked.

## Out of Scope
- Moving files between directories (reclassification into unit directories is not performed in this cycle).
- The `repo_scan` marker family (owned by the frozen `taudit001` Plan).
- `production_paths_allowed` and `security_contract` marker families.

## Dependencies
`plans/20261224-154209_taudit001_repo-scan-marker-normalization.md` (open, frozen): coordinate if the decision record lands in `rules/toolchain.md` section 6; otherwise independent.

## Unresolved Questions
- For the nine subprocess-free unmarked modules: keep in `tests/integration/` as unmarked cross-layer pins, or reclassify in a later cycle. Needs confirmation; this Issue records the decision, it does not perform the move.

## AI Implementation Instruction
Measure before you mark: every added marker must be backed by a per-file subprocess citation. Do not deselect more tests than measured. Record before/after collect-only counts in the Plan's Validation rows as deltas.

## Traceability
- **Workflow phase**: `test-audit` (whole-suite audit of 2026-12-25, Task T-002 / Finding F-003)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-072351
- **Related target files**: `tests/integration/test_agent_integration.py`, `tests/integration/test_mcp_transport_crash.py`, `tests/integration/test_production_security_regression.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
