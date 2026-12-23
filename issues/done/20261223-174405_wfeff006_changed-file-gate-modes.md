# Add changed-file or cached modes to the slow fast-mode gate checkers

## Priority
Low

## Summary
Three checkers that run in the fast validation gate scan everything even when few files changed: `check_test_taxonomy.py`, `check_workitem_structure.py --archived-status` and `check_mock_patch_targets.py`. Scope them to the changed files, or cache the result by file hash.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). Per-command wall time on 2026-12-23 (`Operationally observed`): `check_workitem_structure.py --archived-status` 4.7 s, `check_test_taxonomy.py` 4.3 s, `check_mock_patch_targets.py` 3.0 s, `check_adr_invariant_matrix.py` 1.8 s, `check_docs_quality.py` 1.7 s; the 17 commands timed together took 28.8 s when run one after another (`python3` timing script, scratch). The gate definitions are in `tools/_validation_gate_defs.py` (`Explicit in code`). `run_validation_gates.py` already runs consecutive non-exclusive gates concurrently, so the real wall time is lower (not measured).

## Problem
Each gate run costs a fixed amount of time regardless of the change. The archived-status check reads the whole archive.

## Reason for Change
The gates run at the end of every task, so a few seconds per checker add up.

## Implementation Intent
First measure the wall time of `uv run python tools/run_validation_gates.py` for a typical change (`Needs confirmation`). Then give each of the three checkers an optional changed-file argument, as other gates already do through `__CHANGED_FILES__`, and keep the full scan for the full mode.

## Target Files or Areas
- `tools/check_test_taxonomy.py`
- `tools/check_workitem_structure.py`
- `tools/check_mock_patch_targets.py`
- `tools/_validation_gate_defs.py`

## Required Changes
- Measure the end-to-end gate time and record it in the PR.
- Add the changed-file argument only where it saves more than 2 s.
- Keep the full scan in the full mode and in CI.

## Constraints
A scoped run must not miss a finding the full run reports for the changed files. Baselines (`check_test_taxonomy` baseline) stay valid.

## Acceptance Criteria
- The gate time for a typical change is recorded before and after.
- A fixture with a finding in a changed file is reported in the scoped mode.
- The full mode reports the same findings as before.

## Testing Expectations
- Tests for scoped and full runs of each changed checker.
- `uv run python tools/run_validation_gates.py` and `--full` pass.

## Documentation Impact
Update the gate and tool rows in `rules/tool-gates.md` and `tools/TOOL_DESCRIPTIONS.md` if the commands change.

## Out of Scope
- Changing gate selection rules.
- Speeding up checkers that cost under 2 s.

## Dependencies
N/A: none

## Unresolved Questions
The actual wall time of the fast gate run for a typical change is unknown (the checkers were timed one by one).

## AI Implementation Instruction
Measure first. Stop and report if the end-to-end saving is under 3 s.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Measured: the fast gate run took 12.0 s for a 30-file change and 4.6 s without the three checkers (two runs each).
- Measured: without `check_test_taxonomy` and `check_archived_status` it took 6.3 s; without `check_mock_patch_targets` alone, 10.1 s (1.9 s saved).
- Decided: scope the first two only. `check_mock_patch_targets` saves under the 2 s bar and cannot be scoped safely when a source module changes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174405
- **Related target files**: tools/check_test_taxonomy.py, tools/check_workitem_structure.py, tools/check_mock_patch_targets.py, tools/_validation_gate_defs.py
