# Build the maintenance_op audit record in one place

## Priority
Low

## Summary
Give the five maintenance paths one constructor for their `maintenance_op` event.

## Background
N/A: covered by Summary

## Problem
`AuditEvent(event_id=str(uuid.uuid4()), event_type="maintenance_op", occurred_at=time.time(), source=SOURCE, outcome="ok", details_json=...)` is written five times: `maintenance_backup.py:287`, `maintenance_export.py:203`, `maintenance_query.py:226`, `maintenance_resolve.py:71`, `maintenance_restore.py:280`. Each module also defines `SOURCE = "maintenance"`.

## Reason for Change
A change to the maintenance record envelope has to be made in five places, and a missed one still type-checks.

## Implementation Intent
Add one function, for example `maintenance_event(details: dict[str, str]) -> AuditEvent`, in `scripts/audit_store/events.py`, the event contract authority. Callers keep building their own `details_json`.

## Target Files or Areas
- `scripts/audit_store/events.py`
- `scripts/audit_store/maintenance_backup.py`, `maintenance_export.py`, `maintenance_query.py`, `maintenance_resolve.py`, `maintenance_restore.py`

## Required Changes
- Add the constructor.
- Replace the five inline constructions and delete the five `SOURCE` constants and unused `uuid`/`time` imports.

## Constraints
Stored field values and `details_json` keys are unchanged. `retention_purged` (source `retention`) is not routed through this function.

## Acceptance Criteria
- `rg -n 'event_type="maintenance_op"' scripts` finds one site.
- Existing record assertions pass.

## Testing Expectations
Run `ruff check`, `ruff format --check`, `mypy`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/audit_store`.

## Documentation Impact
N/A: no documented behavior changes

## Out of Scope
Record contents and append ordering.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165432
- **Related target files**: scripts/audit_store/events.py, scripts/audit_store/maintenance_*.py

## Verification (adversarial, 2026-12-25)
- Confirmed: five identical constructions; `SOURCE` is read only by them (`tests/audit_store/test_retention.py` reads `retention.SOURCE`, which stays).
