## Goal
Implement `REQ-001` to `REQ-004`: a turn cancelled during task creation records `halted`.

## Scope
**Release unit**: N/A: not part of a release unit

- The init await in `execute_turn` and its companion tests in `tests/agent/test_orchestrator.py`.

## Assumptions
- Delaying cancellation by the remaining init time is acceptable: it is one queued store insert.
- The `diff-cover` baseline was not measured during planning. Measure it before editing, on a tree without other sessions' changes.
- Past full-suite failures match this window by signature only; three full-suite runs after the fix check it.

## Design decisions
- The submitted init always settles before `CancelledError` leaves `execute_turn`; the existing `finally` write then marks the task.
- `_record_exit_status` stays synchronous, and `run_store_call` is unchanged.

## Alternatives considered
- Keep `pending`: rejected, it contradicts the documented Operational Notes.
- Block the event loop on the submission, or queue the write on the worker: rejected, each breaks a recorded threading decision.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
1. Add a private async helper (new) that runs `_init_workflow_task` through `run_store_call` and settles it under cancellation.
2. In `execute_turn`, replace the direct `await run_store_call(...)` with the helper, bind `task`, then re-raise the returned cancellation before `_activate_workflow`.

### Method
- Helper: `init = asyncio.ensure_future(run_store_call(...))`, then `await asyncio.shield(init)`.
- On `asyncio.CancelledError`, keep the exception object. While `init` is not done, `await asyncio.wait({init})` inside a `try` that ignores further `CancelledError`. `asyncio.wait` does not cancel `init`.
- Return the init result (or `None`) and the kept exception (or `None`).

### Details
- Read `init.cancelled()` before `init.exception()`: loop teardown can cancel the init task itself.
- If `init` raised after a cancellation, log the error, return no result, and keep the cancellation. `task` stays `None`.
- Without a cancellation, an init exception propagates unchanged.
- `execute_turn` raises the kept exception inside its `try`, so `except asyncio.CancelledError` sets `exit_reason`.
- Comment the helper with the reason: the row may already exist, and only the bound task can be marked.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: in both cancellation tests set an `asyncio.Event` in `execute_stage` and await it with `asyncio.wait_for` instead of `asyncio.sleep(0.05)`; add an init-window test that blocks the patched `audit_workflow_start` on a `threading.Event` with a bounded wait, cancels once and twice, checks the runner is not done, then releases.
  - Validation: the init-window test fails before the fix and passes after it.

## Compatibility considerations
- Cancellation returns after the pending insert finishes. The successful and failing paths are unchanged.

## Security considerations
N/A: no input, permission, or secret handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Write the new test first and confirm it fails before the fix.
- `uv run pytest tests/agent/test_orchestrator.py -n logical -q` three times; `uv run pytest tests/agent/test_orchestrator.py -n 0 -q` once.
- Full suite three consecutive times, coverage, and `diff-cover` per `rules/toolchain.md`.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Completion criteria
- A cancellation during init yields `store.calls == ['halted']` and raises `CancelledError`, for single and double cancel.
- `test_failure_before_engine_start_keeps_pending` still passes.

## Out of Scope
- `scripts/shared/store_offload.py`, the engine, the store layer, and the preparation-failure path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the regression tests and confirm they fail | Completed | 2026-12-22 | 2026-12-22 | Init-window test failed before the fix |
| 2 | Implement the change in Implementation > Procedure | Completed | 2026-12-22 | 2026-12-22 | Files: scripts/agent/workflow_engine_adapter.py |
| 3 | Event-synchronize the two existing cancellation tests | Completed | 2026-12-22 | 2026-12-22 | Two more tests added for the init-failure and init-cancelled branches, needed for diff-cover (87% to 100%) |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | orchestrator file passed 3 times with -n logical. Full suite 3 runs: only 3 mdq tests that also fail at HEAD (host allowed_dirs setting), plus 1 leftover check on another session's unfinished plan in runs 1-2 |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261222-152915_cancelrev001_cancellation-window-pending-task.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-214628_cancelrev001_cancellation-window-pending-task.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-220515
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`
