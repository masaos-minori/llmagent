# Remove the maintenance job members left over from the retired Memory commands

## Priority
Low

## Summary
`MaintenanceJobRegistry` keeps grant recording, progress recording, per-call profile overrides and operation profiles that no production code uses. Remove them.

## Background
The plan `plans/done/20261124-001800_cliplc003_maintenance-job-framework.md` added recorded grants for the `--confirm` and `--allow-loss` flags of the Memory maintenance commands (owner decision OD-03). Commit `34e285b12` removed those commands (`cmd_memory.py`, `memory_rebuild_ops.py`), and `rg -n -e 'allow.loss' -e '--confirm' -e memory_rebuild scripts/agent` finds nothing.

## Problem
Checked with `rg` over `scripts/`, `tests/`, `tools/`, `docs/`:
- `record_grant` and `MaintenanceJobRegistry.grant` have no caller at all; `MaintenanceJob.grants` is written only by `record_grant`.
- `record_progress` and `running_writer` are called only by tests.
- The `approval_level`, `cancelability` and `is_write` arguments of `register` are passed only by tests. `MaintenanceJobRunner.run` passes none of them.
- The `reindex`, `delete` and `import` entries of `OPERATION_PROFILES` are never requested by production code.
- `finish` repeats the state set of `JobState.is_terminal`.
- The `authorize` docstring still describes `record_grant` as a source of approval.

## Reason for Change
The overrides let a caller lower an operation's declared approval level, which the module comment says is a property of the operation. The other members describe features that no longer exist.

## Implementation Intent
Delete the unused members and overrides, and move the tests to the declared profiles of operations that production runs.

## Target Files or Areas
- `scripts/agent/services/maintenance_jobs.py`
- `tests/agent/services/test_maintenance_jobs.py`
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

## Required Changes
- Remove `record_grant`, `grant`, `MaintenanceJob.grants`, `record_progress`, `running_writer`, the three override arguments of `register`, and the `reindex`, `delete`, `import` profiles.
- Use `state.is_terminal` in `finish`.
- Correct the `authorize` and module docstrings.
- Retarget tests to the remaining operations; assert the writer slot through `JobConflictError`.
- Regenerate the reference table.

## Constraints
- Approval, writer-slot, cancellation and terminal-state rules do not change.
- `/jobs status` output does not change, so `MaintenanceJob.progress` stays.

## Acceptance Criteria
- `rg -w 'record_grant|record_progress|running_writer' scripts tests docs/23_agent` finds nothing.
- `register` takes its level, cancelability and write flag only from `profile_for`.
- The approval, conflict and cancellation tests pass, and `uv run python tools/generate_reference_table.py --type agent_subpackages --check` passes.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated API reference. No prose change is expected.

## Out of Scope
The `progress` line of `/jobs status`, and the `/jobs` commands.

## Dependencies
N/A: none

## Unresolved Questions
The `progress` line always shows 0 once nothing records progress. Removing it changes command output and needs a separate maintainer decision.

## AI Implementation Instruction
Re-verify each cited fact with `rg` before editing. Keep the diff to the listed files and their tests. Behavior-preserving: stop and report if a production caller or an observable difference appears.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210328
- **Related target files**: `scripts/agent/services/maintenance_jobs.py`, `tests/agent/services/test_maintenance_jobs.py`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
