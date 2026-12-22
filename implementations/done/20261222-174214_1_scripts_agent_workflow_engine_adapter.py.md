## Goal
Make the prep-failure `halted` write in `WorkflowEngineAdapter._run_turn_entry` best-effort so a `sqlite3.Error` from it can never replace the routed `WorkflowHaltError`, mask `prepared_exc`, or skip halt routing (REQ-001; REQ-002; REQ-003 covers the injection test).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No owner objection to the guard posture (Plan Assumptions): the unguarded branch was not an intended distinction from `_record_exit_status`.
- Adversarial correction recorded in the Plan (Step 3a): flowrev001 landed, so the write is `await run_store_call(self._state_store.update_task_status, task.task_id, "halted")` (`scripts/agent/workflow_engine_adapter.py:243-245`) and the guard wraps that awaited call; `except Exception` does not catch `asyncio.CancelledError`, which must keep propagating.
- The `finally` block of `execute_turn` calls `_record_exit_status`, a second best-effort write of the same status with its own log message; the new guard message must differ from it so the test can identify the prep write's failure.
- Overlaps with replrev003 on the test module are compatible (Plan): this adds a new test, no shared assertion.

## Design decisions
- Log with `logger.error` and the message `Failed to record halted status for task %s after turn-entry failure: %s`, carrying the task id and the exception, then fall through to the unchanged `raise WorkflowHaltError(...) from prepared_exc`.
- The `noqa: BLE001` justification mirrors `_record_exit_status`'s format: the status write is best-effort and a failure must not replace the halt.

## Alternatives considered
- Add a typed handler for `sqlite3.Error` in `execute_turn`: rejected in the Plan (the typed handler list stays unchanged; the guard keeps the failure contract identical to `_record_exit_status`).

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
- In `_run_turn_entry`, inside `if task.task_id:`, wrap the `await run_store_call(self._state_store.update_task_status, task.task_id, "halted")` call in `try` / `except Exception as write_exc:  # noqa: BLE001 — ...` and log the failure as above.
- Leave `raise WorkflowHaltError(f"Turn-entry preparation failed: {prepared_exc}") from prepared_exc` outside the new `try`, so it still runs on both the success and the failure path.

### Method
- Locate the block by its text (`except Exception as prepared_exc:`); the new test builds its failure by making `StateStore.update_task_status` raise only for the `"halted"` status, and asserts `error_kind == "workflow_halted"`, that the raised cause chain reaches `prepared_exc`, and that a log record with the guard's message exists.

### Details
- The test must not assert the total number of `update_task_status` calls, because `_record_exit_status` adds a second attempt in `finally`.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: add `test_prep_failure_halted_write_error_does_not_replace_the_halt` (new) in `TestEntryWorkFailureIsNotRetried`, reusing its temp `StateStore` setup, with `update_task_status` raising `sqlite3.OperationalError`.
  - Validation: `uv run pytest tests/agent/test_orchestrator.py -q -k EntryWorkFailure`.

## Compatibility considerations
N/A: only the failure path of the prep branch changes; the success-path ordering (status write before the raise) and the handler list are unchanged.

## Security considerations
N/A: no input, path, or trust boundary changes; the log line carries a task id and the exception text, as `_record_exit_status` does.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow -q` (`TestEntryWorkFailureIsNotRetried` and the status-write accounting tests unchanged).
- `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` on the changed `scripts/` lines (the injection test covers them).

## Completion criteria
- With `update_task_status` raising on the prep path, `execute_turn` still reports `workflow_halted`, runs `_handle_workflow_halt`, chains `prepared_exc`, and logs the guard message (AC-1, AC-2); the existing halted-contract and accounting tests pass unchanged (AC-3).

## Out of Scope
- The threading route of the write (flowrev001), `execute_turn`'s typed handlers, the status table schema, and the engine's own terminal writes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Guard the prep-failure `halted` write in `_run_turn_entry` with a logged best-effort `except Exception` | Completed | 20261222-175426 | 20261222-175426 | Files: scripts/agent/workflow_engine_adapter.py, tests/agent/test_orchestrator.py; new test fails without the guard; diff-cover 100%; docs N/A (Plan) |
| 2 | Add the failure-injection test next to `TestEntryWorkFailureIsNotRetried` | Completed | 20261222-175426 | 20261222-175426 | Files: scripts/agent/workflow_engine_adapter.py, tests/agent/test_orchestrator.py; new test fails without the guard; diff-cover 100%; docs N/A (Plan) |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, lint-imports, fast gates, diff-cover | Completed | 20261222-175426 | 20261222-175426 | Files: scripts/agent/workflow_engine_adapter.py, tests/agent/test_orchestrator.py; new test fails without the guard; diff-cover 100%; docs N/A (Plan) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (guarded, logged halted write), `REQ-002` (cause chain and handlers unchanged), `REQ-003` (injection test), `REQ-004` (existing tests unchanged)
- **Source issue**: issues/20261221-020058_flowrev002_unguarded-halted-write.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222400_flowrev002_unguarded-halted-write.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174214
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`
