# Report a partly run maintenance job as unknown

## Priority
Low

## Summary
A maintenance job that raises after it has committed an effect is answered `store_refused`. Answer it as an unknown outcome.

## Background
`issues/done/20261226-000044_auditmaint001_wait-for-maintenance-results.md` fixed the timeout cases only.

## Problem
`Explicit in code`: `AuditWriterServer._maintenance_dispatch()` maps every exception to `ERR_STORE_REFUSED`. `retention.run_purge()` commits each stream's deletes separately and then appends the purge event, so a failure in that append or in a later stream leaves committed deletes behind a refusal. `export` and `backup` can likewise publish files before their `maintenance_op` append fails (`Strongly implied`).

`db_10_audit_store.md` defines `refused` as decided before the row was written and says a refused request appends nothing because the run never started.

## Reason for Change
An operator who is told a destructive command was refused may act on a wrong state.

## Implementation Intent
Distinguish a failure before any effect (argument refusals such as an unknown operation or duplicate hold) from a failure after the job may have changed state, and answer the latter with the existing `append_unknown` code.

## Target Files or Areas
- `scripts/audit_store/writer_server.py`
- `scripts/audit_store/retention.py`
- `tests/audit_store/`
- `docs/41_db/db_10_audit_store.md`

## Required Changes
- Add a failing test: a purge whose event append raises.
- Carry whether an effect may exist from the job to the reply mapping.

## Constraints
The reply code set is closed; reuse an existing code. Clear refusals stay `store_refused`. No change to the deletion rules.

## Acceptance Criteria
- A purge that fails after a commit is not answered `store_refused`.
- A job that fails before any effect is still refused.

## Testing Expectations
`uv run pytest tests/audit_store`, ruff, mypy.

## Documentation Impact
Maintenance socket failure behavior in `db_10_audit_store.md`.

## Out of Scope
Making a multi-stream purge atomic.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change to outcome classification.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-010724
- **Related target files**: `scripts/audit_store/writer_server.py`, `scripts/audit_store/retention.py`, `tests/audit_store/`, `docs/41_db/db_10_audit_store.md`
