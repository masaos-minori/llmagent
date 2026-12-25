# Remove constant statistics fields from the Session DB service and an unused handler argument

## Priority
Low

## Summary
`DbStats.docs` and `DbStats.chunks` are always zero and read by no production code; `DbSessionOps` stores an output port it never uses. Remove them.

**Correction (2026-12-25 verification)**: `DbHealth.wal_pages` is removed from scope. It is read by production code: `/session health` runs through `MaintenanceJobRunner._report_job`, which prints every field of the result with `dataclasses.asdict`, so the command shows `wal_pages: 0`. Removing the field would change command output, which the Constraints forbid. That part is rejected.

## Background
`DbMaintenanceService` reports only `session.sqlite`. RAG counts come from `RagMaintenanceService.stats_rag`.

## Problem
`DbMaintenanceService.stats` returns `docs=0, chunks=0` as literals. `rg -n '\.docs\b|\.chunks\b' scripts/agent` finds no reader, and the `stats` route returns `None`, so `_report_job` prints no `DbStats` field. `rg -n '_out\b' scripts/agent/commands/db_session_ops.py` finds only the assignment.

## Reason for Change
A zero that looks like a measurement is misleading.

## Implementation Intent
Delete the fields and the constructor argument, and update the tests that construct or assert them.

## Target Files or Areas
- `scripts/agent/services/models.py`
- `scripts/agent/services/db_maintenance_service.py`
- `scripts/agent/commands/db_session_ops.py`
- `scripts/agent/commands/cmd_session.py`
- `tests/agent/services/test_db_maintenance_service.py`
- `tests/agent/commands/test_agent_cmd_session.py`
- `tests/agent/commands/test_command_blocking_offload.py`

## Required Changes
- Remove `docs` and `chunks` from `DbStats`.
- Remove the `out` argument of `DbSessionOps.__init__`.
- Update the affected tests and the generated reference if it lists the fields.

## Constraints
`/session stats` and `/session health` output does not change.

## Acceptance Criteria
- `DbStats` has only `sessions` and `messages` counts.
- The session command and DB maintenance tests pass.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated API reference if needed.

## Out of Scope
Measuring or removing `DbHealth.wal_pages`, and the RAG statistics.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` before editing. Keep the diff to the listed files and their tests. Behavior-preserving: stop and report if a production caller or an observable difference appears.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210328
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/services/test_db_maintenance_service.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`
