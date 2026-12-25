# Split the per-stream batch out of audit retention run_purge

## Priority
Low

## Summary
Extract the body of the per-stream loop of `run_purge` into one function.

## Background
`run_purge` (`audit_store/retention.py`) is the only code that deletes audit rows.

## Problem
One function of over 80 lines mixes cutoff and hold setup, row loading, the transaction with the stop rule and batch bound, failure accounting, and purge-event emission.

## Reason for Change
The stop rule and transaction boundary of an audit deletion path should be reviewable on their own.

## Implementation Intent
Add a function that runs one stream's transaction with the remaining batch allowance and returns the deleted and blocked counts; `run_purge` keeps the loop, the results and the events.

## Target Files or Areas
- `scripts/audit_store/retention.py`
- `tests/audit_store`

## Required Changes
- Extract the per-stream transaction.
- Pass the remaining allowance instead of sharing a counter.

## Constraints
Identical SQL order, `BEGIN IMMEDIATE` scope, first-protected-row stop, batch bound across the run, `batches_run` values, failure counter and `RetentionError`. No statement built from a value.

## Acceptance Criteria
- `run_purge` contains no `BEGIN`, `COMMIT` or `ROLLBACK`.
- Retention tests pass unchanged, including protected-row and batch-bound cases.

## Testing Expectations
`uv run pytest tests/audit_store`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
N/A: internal structure only.

## Out of Scope
Retention policy, legal holds, and the purge event content.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Behavior-preserving.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210916
- **Related target files**: `scripts/audit_store/retention.py`, `tests/audit_store`
