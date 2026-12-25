# Remove unused service exception and result types

## Priority
Low

## Summary
Delete `ConversationStateError`, `DbMaintenanceError`, and `ExportResult` from the agent services package.

## Background
N/A: covered by Summary

## Problem
`Explicit in code`: `rg -nw 'ConversationStateError|DbMaintenanceError' scripts tests` finds only the definitions in `agent/services/exceptions.py`. `ExportResult` in `agent/services/models.py` has no user; the `ExportResult` in `scripts/audit_store/` is a separate class.

## Reason for Change
The types suggest error and result contracts that session services do not implement.

## Implementation Intent
Delete the three definitions and regenerate the reference tables.

## Target Files or Areas
- `scripts/agent/services/exceptions.py`
- `scripts/agent/services/models.py`

## Required Changes
- Delete the three classes and any import that becomes unused.

## Constraints
- `ExportFormat` stays; the export formatter uses it.

## Acceptance Criteria
- `rg -nw 'ConversationStateError|DbMaintenanceError' scripts tests` and `rg -nw 'ExportResult' scripts/agent` return nothing.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- The audit store's `ExportResult`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Delete only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164430
- **Related target files**: scripts/agent/services/exceptions.py, scripts/agent/services/models.py
