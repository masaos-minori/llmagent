# Delete the unused DTOs and helper in scripts/db

## Priority
Low

## Summary
`DocumentRow`, `PurgeCounts` and `coalesce_str` are defined but not used.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. `PurgeCounts` was planned as the return type of `purge_old_sessions` (`plans/done/20260611-160827_plan.md`); the function now returns `MaintenanceResult` with the same two counts in `data`, so there is nothing to wire. `DocumentRow` lost its last user with the store protocols; `plans/done/20261221-135740_dbrev004_store-impl-unused-surface.md` kept the export only because shrinking `__all__` was outside its scope. No manifest or generated document names the three symbols.

## Problem
`Explicit in code`: `models.DocumentRow` appears only in its definition and the package re-export; `models.PurgeCounts` only in those and a re-export in `agent/services/models.py`, with no construction or annotation use; `helper.coalesce_str` only in its definition.

## Reason for Change
Dead types look like live contracts.

## Implementation Intent
Delete the three symbols and their re-exports.

## Target Files or Areas
- `scripts/db/models.py`
- `scripts/db/helper.py`
- `scripts/db/__init__.py`
- `scripts/agent/services/models.py`

## Required Changes
- Delete the symbols and re-export entries.
- Update the module docstring of `agent/services/models.py`, which names `PurgeCounts`.

## Constraints
- Re-run a repository search immediately before deletion.

## Acceptance Criteria
- No reference to the three names remains.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`. Also run `pytest tests/agent`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- `SessionRow`, `MessageRow`, `DbHealthMetrics`, which are used.
- `begin_exclusive`, which only tests call.

## Dependencies
- `issues/20261223-004408_dbref009_db-package-facade.md`: edits the same re-export list.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Deletion only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004409
- **Related target files**: `scripts/db/models.py`, `scripts/db/helper.py`, `scripts/db/__init__.py`, `scripts/agent/services/models.py`
