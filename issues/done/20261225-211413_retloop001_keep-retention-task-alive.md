# Keep the retention task alive when reading its state fails

## Priority
Medium

## Summary
A SQLite error while `run_retention_cycle` reads its state ends the maintenance task; also give the two retention queries one blocker definition.

## Background
`run_retention_cycle` documents that it raises nothing so that the task cannot crash.

## Problem
- `get_retention_state(conn)` is called before the `try`, and `retention_loop` catches only `RuntimeError`. Reproduced: `run_retention_cycle` raises `sqlite3.OperationalError`.
- `_ELIGIBLE_EVENT_SQL` and `_BLOCKED_COUNT_SQL` repeat the same blocker predicate by hand, kept equal only by a comment.

## Reason for Change
One transient lock or I/O error stops purging until restart; health then reports `retention_task_stopped`. A blocker added to one query only would purge Events that health counts as blocked.

## Implementation Intent
Move the state read under the same error handling and build both queries from one predicate constant.

## Target Files or Areas
- `scripts/eventbus/retention.py`
- `tests/eventbus/test_eventbus_retention.py`

## Required Changes
- Cover the state read with the failure path (without writing a floor that was never read).
- Define the blocker predicate once.

## Constraints
Purge eligibility (ADR-006 Decision Detail 19, INV-19, INV-21) is unchanged. The floor never moves backwards.

## Acceptance Criteria
- A failing state read returns `RESULT_FAILED` and the next cycle runs.
- The blocker predicate appears once; existing retention tests pass.

## Testing Expectations
`uv run pytest tests/eventbus`, ruff, mypy.

## Documentation Impact
N/A: documented behaviour is what the fix restores.

## Out of Scope
- DLQ and authorization sweep loops.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Note `_record_cycle_result` upserts the floor: do not overwrite it with 0 when the read failed.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/eventbus/retention.py`, `tests/eventbus/test_eventbus_retention.py`
