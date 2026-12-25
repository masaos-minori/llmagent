# Move the WAL backup refusal checks out of `_backup_step`

## Priority
Medium

## Summary
Extract the four refusal checks of `WalCheckpointManager._backup_step` into one method, so the backup body reads as resolve, check, publish.

## Background
`issues/done/20261224-105215_wal001_checkpoint-step-split.md` split `_checkpoint_step` and listed `_backup_step` as out of scope. `uv run radon cc -s scripts/agent/wal_checkpoint_manager.py` now reports `_backup_step` as C(11), the only C-rated method of the module.

## Problem
`_backup_step` nests `try` / `with` / `if db_path` around four consecutive blocks (path outside `allowed_root`, directory not writable, deadline spent, stop requested). Each block logs a warning, appends one `(label, text)` pair and returns. The publish step that the method exists for is at the bottom of that nesting.

## Reason for Change
This is the shutdown path, where a mistake in check order or a lost early return is only visible during an incident.

## Implementation Intent
Add one private method that takes the database path, the deadline and the stop event and returns the refusal `(label, text)` or `None`, logging the warning at the point of refusal.

## Target Files or Areas
- `scripts/agent/wal_checkpoint_manager.py`
- `tests/agent/test_wal_checkpoint_manager.py`

## Required Changes
- Extract the four checks into the new method, in the current order.
- In `_backup_step`, append the returned pair to `errors` and return when it is not `None`.
- Return early when `db_path` is empty instead of nesting the body.

## Constraints
- Same check order, labels, message texts, log levels and log arguments.
- The `allowed_root` confinement check stays first and fail-closed.
- The connection stays in the worker thread.

## Acceptance Criteria
- `radon cc` reports `_backup_step` and the new method at B or better.
- `tests/agent/test_wal_checkpoint_manager.py` and the WAL backup tests in `tests/agent/test_repl.py` pass without edits to their expectations.

## Testing Expectations
`uv run pytest` on the affected test modules, then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
None: internal decomposition.

## Out of Scope
`_publish_backup`, `_checkpoint_step`, `_is_db_path_allowed`, and the backup file name.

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
- **Related target files**: `scripts/agent/wal_checkpoint_manager.py`, `tests/agent/test_wal_checkpoint_manager.py`
