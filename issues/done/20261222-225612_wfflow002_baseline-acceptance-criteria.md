# Baseline acceptance criteria before a plan freezes them

## Priority
Medium

## Summary
Require that each command-based acceptance criterion is run once, or marked as not runnable on the host, before the plan is frozen.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Operationally observed`: a criterion of three passing full-suite runs could not be met, because three mdq tests fail at `HEAD`.
- `Operationally observed`: a stress loop named as a flake detector reported 0 failures before the fix.
- `Explicit in code`: `tools/compare_test_baseline.py` reads `tools/known_test_failures_baseline.txt`; the three mdq tests are not in it.

## Problem
Criteria are written without a baseline, so some cannot be met or prove nothing.

## Reason for Change
An implementer must reinterpret the criteria during implementation.

## Implementation Intent
Make the plan stage record the baseline result of each criterion, and phrase suite criteria as no new failure against the baseline.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `templates/plan.md`
- `tools/known_test_failures_baseline.txt`

## Required Changes
- Add the baseline step and the wording rule.
- Record a criterion that the host cannot run as a named hand-off.
- Register the three mdq failures in the baseline with an issue path, or fix their host dependency.

## Constraints
- Do not skip or deselect a failing test.
- A detector must fail before the fix to count as evidence.

## Acceptance Criteria
- The workflow states the rule and `templates/plan.md` has a place for the result.
- A full run on the current host reports no unexplained failure.

## Testing Expectations
- `uv run python tools/compare_test_baseline.py` on a full-run JUnit file.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and template files only.

## Out of Scope
- Changing the coverage threshold.

## Dependencies
N/A: none

## Unresolved Questions
- `不明`: whether all three mdq tests fail for the same host setting. Two logged `allowed_dir_invalid`.
- Owner decision: fix the tests' host dependency (recommended) or only baseline them.

## AI Implementation Instruction
- Confirm the cause of each mdq failure before registering it.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Verified by command`: the three failures reproduce. All three report `allowed_dir_invalid`: `test_mdq_capacity_wiring.py::TestHealthBody::test_health_handler_refreshes_then_passes_the_tracker`, `test_mdq_health_posture.py::TestBindGate::test_validated_posture_does_not_block_bind`, `test_posture_gate_start_path.py::test_running_the_mdq_entry_module_goes_through_real_run_http`.
- `Verified by command`: `/opt/llm/docs` does not exist on this host. `.github/workflows/ci.yml` creates it, so CI passes.
- `Verified by command`: rewriting `/opt/llm/docs` into the isolated test root in `tests/conftest.py` makes the three test files pass (50 passed, trial in a temporary worktree).
- The observed stress-loop result was not re-checked.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225612
- **Related target files**: `skills/issue-to-plan/workflow.md`, `templates/plan.md`, `tools/known_test_failures_baseline.txt`
