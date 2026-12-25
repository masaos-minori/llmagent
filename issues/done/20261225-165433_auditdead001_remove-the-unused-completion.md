# Remove the unused completion-outcome set and identity extension map

## Priority
Low

## Summary
Delete `retention.COMPLETION_OUTCOMES` and `maintenance_export.EXTENSIONS`.

## Background
N/A: covered by Summary

## Problem
- `rg -nw COMPLETION_OUTCOMES .` finds only its definition (`retention.py:48`). The rule it names is written literally in `_SELECT_COMPLETIONS` (`retention.py:65-67`).
- `EXTENSIONS` (`maintenance_export.py:52`) maps each member of `EXPORT_FORMATS` (`:49`) to itself and has one use (`:109`); no test or tool reads it.

## Reason for Change
Both look like authorities that a change would have to update, and neither is.

## Implementation Intent
Delete both; build the export file name from `fmt`, which is already checked against `EXPORT_FORMATS`.

## Target Files or Areas
- `scripts/audit_store/retention.py`
- `scripts/audit_store/maintenance_export.py`

## Required Changes
- Delete the two definitions.
- Use `fmt` as the suffix.

## Constraints
Export file names and the SQL text are unchanged.

## Acceptance Criteria
- `rg -nw 'COMPLETION_OUTCOMES|EXTENSIONS' scripts/audit_store` returns nothing.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/audit_store`.

## Documentation Impact
N/A: no document names either symbol

## Out of Scope
Members pinned by tests (`REQUEST_KINDS`, `FINDING_REASONS`).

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
- **Generated at**: 20261225-165433
- **Related target files**: scripts/audit_store/retention.py, scripts/audit_store/maintenance_export.py
