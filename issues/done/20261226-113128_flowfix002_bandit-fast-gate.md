# Run bandit in the fast validation gates for scripts changes

## Priority
High

## Summary
A change under `scripts/` can pass the default validation run and then fail the CI Security scan. Run `bandit` in fast mode for such changes.

## Background
`tools/_validation_gate_toolchain.py` defines the `bandit` gate with `mode=MODE_FULL`, and `select_gates` in `tools/run_validation_gates.py` selects toolchain gates only in full mode (`Explicit in code`). `skills/git-commit-and-sync/workflow.md` Phase 4 runs the default fast mode. The CI `lint` job runs `uv run bandit -r scripts/ -ll`.

## Problem
The pre-commit validation does not run a scan that a required CI check runs.

## Reason for Change
On 2026-12-26 the CI Security scan on `master` failed with B608 findings (`Operationally observed`, `gh run view --log-failed`), and a follow-up commit added the suppressions (`f2446de59`).

## Implementation Intent
Select the existing `bandit` gate in fast mode when a Python file under `scripts/` changed, and keep one definition of the command.

## Target Files or Areas
- `tools/_validation_gate_toolchain.py`
- `tools/run_validation_gates.py`
- `tests/tools/test_run_validation_gates.py`
- `rules/toolchain.md`

## Required Changes
- Let fast mode select `bandit` for `scripts/**/*.py` changes.
- Update the test that asserts fast mode selects no toolchain gate.
- Update the fast mode description.

## Constraints
Fast mode grows by the scan time: 31 s wall clock for `uv run bandit -r scripts/ -ll` on the development host.

## Acceptance Criteria
- A diff with a new B608 finding under `scripts/` makes the default run report `Fail`.
- A diff without `scripts/` Python files does not run `bandit`.
- Full mode is unchanged.

## Testing Expectations
Unit tests for gate selection in both modes; ruff and mypy on the changed tool files.

## Documentation Impact
`rules/toolchain.md`: which gates fast mode runs.

## Out of Scope
Existing suppressions; the CI workflow; running tests in fast mode.

## Dependencies
N/A: none

## Unresolved Questions
- The gate passes `-c pyproject.toml` and the CI step does not. `Needs confirmation` whether both report the same findings.
- `mypy` and `lint-imports` are full-mode toolchain gates too. Whether another hook already covers them before a commit is `Needs confirmation`; they are not part of this issue.

## AI Implementation Instruction
Keep the change to gate selection. Do not edit files under `scripts/`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-113128
- **Related target files**: tools/_validation_gate_toolchain.py, tools/run_validation_gates.py, tests/tools/test_run_validation_gates.py, rules/toolchain.md
