# Make the prep-failure halted write best-effort so a DB fault cannot replace the routed halt

## Priority
Medium

## Summary
`WorkflowEngineAdapter._run_turn_entry`'s prep-failure branch writes the task status `halted` unguarded before raising `WorkflowHaltError`. If that write itself fails, the `sqlite3.Error` escapes past `execute_turn`'s typed handlers, the halt routing and `on_error` reporting are skipped, and the `tasks` row stays `pending`. Give the write the same best-effort guard `_record_exit_status` already uses.

## Background
In `scripts/agent/workflow_engine_adapter.py`, the prep-failure branch catches `except Exception as prepared_exc` and calls `self._state_store.update_task_status(task.task_id, "halted")` directly, then raises `WorkflowHaltError(...) from prepared_exc`. `execute_turn`'s except clauses cover only `WorkflowTimeoutError`, `WorkflowHaltError`, `WorkflowStageFailure`, and `CancelledError`, so a `sqlite3.Error` from that write propagates raw. The sibling `_record_exit_status` writes the same table with a guarded `except Exception` whose noqa comment states the contract: updating task status is best-effort and must not abort the turn. The halted-write contract itself is locked by `TestEntryWorkFailureIsNotRetried` in `tests/agent/test_orchestrator.py` and documented in `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (see `issues/done/` wfreview007); no test injects a failure into this write.

## Problem
An infrequent DB fault converts a documented halt outcome into an undocumented raw-DB failure: the original `prepared_exc` is masked, the orchestrator records `error_kind` as the DB exception class name, `_handle_workflow_halt` never runs, and the status row the halt exists to write stays `pending` — diverging from the workflow status table the docs define.

## Reason for Change
The file already encodes the correct posture for the same write in `_record_exit_status`; the two entry points to the same status write must not have different failure contracts.

## Implementation Intent
Wrap the prep-failure halted write in a guarded `except Exception` that logs the write failure (with the task id and target status) and then still raises `WorkflowHaltError` from `prepared_exc`, so the halt routing is guaranteed and the write failure is observable as a log line rather than a replacement exception.

## Target Files or Areas
- `scripts/agent/workflow_engine_adapter.py` (`_run_turn_entry`)
- `tests/agent/test_orchestrator.py` (or the adapter test module)

## Required Changes
- Guarded best-effort write in the prep-failure branch, matching `_record_exit_status`'s posture and noqa justification format.
- A test injecting a failing `update_task_status` in the prep-failure path that asserts `WorkflowHaltError` is still raised, the original cause is chained, and the failure is logged.

## Constraints
- The halted write remains attempted first (status-before-raise ordering) on the success path.
- `WorkflowHaltError`'s message keeps the original `prepared_exc` chained (`from prepared_exc`).
- No change to `execute_turn`'s typed handler list.

## Acceptance Criteria
- With `update_task_status` failing, `execute_turn` routes the turn through the normal halt path and reports `error_kind` as the halt, not the DB error.
- The new test passes alongside `TestEntryWorkFailureIsNotRetried`.

## Testing Expectations
Targeted pytest on the orchestrator/adapter workflow test modules. No full-suite run.

## Documentation Impact
None if the workflow docs' halted-status description stays accurate (it describes the intended outcome, which this fix guarantees under failure). No new content.

## Out of Scope
The threading route for this write (issues/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md decides where the write executes, not how it fails); the status table schema; the engine's own terminal writes.

## Dependencies
- `issues/done/20261103-134148_wfreview007_docs-turn-status-table-vs-adapter-halt-write.md` (landed) — the halted-status contract this fix must guarantee under DB failure.

## Unresolved Questions
- None for the guard itself. Whether leaving the branch unguarded was ever intentional was checked only against tests (none inject this failure); treat the guard as the intended posture unless the owner objects.

## AI Implementation Instruction
Mirror `_record_exit_status`'s guard pattern (log, do not abort) at the prep-failure site and add the injection test. Do not restructure the halt taxonomy.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-020058
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`
