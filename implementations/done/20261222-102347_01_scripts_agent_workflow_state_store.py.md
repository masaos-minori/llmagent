## Goal

Make the long-lived workflow connection safe for cross-thread sequential use: open it with
`check_same_thread=False` and serialize every connection operation behind one internal lock, so
offloaded `asyncio.to_thread` calls from plan rows 2-7 never touch the connection concurrently.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): execute first; rows 02-07 depend on this row's lock as the serialization foundation; the Phase 1 gate runs before row 02

## Assumptions
- `SQLiteHelper.open()` accepts `check_same_thread` (verified in `scripts/db/helper.py` `open()` signature; `scripts/db/helper.py` is a reference file, not modified).
- WAL mode, `sqlite_busy_timeout_ms = 30000`, the write gate, and `interrupt_when` are thread-agnostic; the lock only orders connection use, it does not replace them.
- One event loop and one worker set per concern (orchestrator runs one turn at a time), so a single process-wide lock per `StateStore` instance is sufficient.

## Design decisions
- One `threading.Lock` held for the full duration of each public connection operation (REQ-001, AC-1): serialization is at operation granularity, not statement granularity, so a long write queues later writes as intended (Plan Risks, busy_timeout note).
- No nested store calls inside one locked operation; `interrupt_when` stays lock-free at store level (Plan Risks mitigation): arming/disarming must not queue behind the write it interrupts.
- The synchronous public API stays unchanged for non-async callers (REQ-003): startup recovery, shutdown coordinator, session diagnostics, `ToolCallRecorder` protocol, and sync tests keep calling the same sync methods.

## Alternatives considered
- Per-call short-lived connections: rejected (Plan D2) — breaks `interrupt_when` and shutdown coordination on the long-lived connection.
- Replacing sync methods with per-method async APIs: rejected (Plan D2) — ripples into `ToolCallRecorder` protocol fakes in tests and startup-thread callers, violating REQ-003.
- No lock, relying on `check_same_thread=False` alone: rejected — the doc exception requires sequential use only, never concurrent.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
- In `__init__`, open the helper with `check_same_thread=False` alongside the existing `write_mode=True, row_factory=True` arguments.
- Add one internal lock field (e.g. `self._op_lock = threading.Lock()`).
- Wrap each connection operation body with `with self._op_lock:`: `create_task`, `update_task_status`, `get_task_by_id`, `finish_attempt`, `begin_stage_if_new`, `record_tool_call`, `finalize_tool_call`, `record_artifact`, `classify_stale_pending`, `reconstruct_replay_directives`, `_scalar_count` getters (`get_task_count`, `get_workflow_count`, `get_execute_attempt_count`, `get_artifact_uris`), `recover_stale_attempts`, `purge_finished_workflow_events`.

### Method
Direct field addition and `with` wrapping; no signature changes, no new public symbols. Keep the lock private to the instance.

### Details
- Lock held per single operation only; verify no operation calls another `StateStore` method inside its locked body before wrapping (Plan Risks deadlock mitigation).
- `interrupt_when` and non-connection helpers (row counts, `close`) stay outside the lock.
- English comments only; module docstring gains one sentence on the serialized cross-thread pattern (mirrors `rules/coding.md`).

## Compatibility considerations
- `tests/agent/workflow/*` and `tests/agent/test_orchestrator.py` green.
- Documented pin deviation (REQ-007): `_ProbeStateStore` in `tests/agent/test_orchestrator.py` bypasses
  `StateStore.__init__`, so it could not stay byte-identical once the store became cross-thread. The
  probe's `__init__` was updated to mirror the constructor (opens its connection with
  `check_same_thread=False` and creates `self._op_lock`); no assertion or behavior expectation changed.
  A lazy lock accessor was considered and rejected — the test double should mirror the production
  constructor rather than production code accommodating a bypassed `__init__`.
- Sync callers and characterization tests (`tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py`) must pass unchanged (REQ-007): behavior is identical when calls come from one thread.
- `scripts/agent/factory.py` wiring (`ctx.workflow.tool_call_recorder = store`) unchanged; the protocol in `scripts/agent/context.py` stays sync.

## Security considerations
N/A: no new trust boundary; same process-local SQLite connection, lock is internal.

## Rollback considerations
Single-file revert: restore the `open()` argument and remove the lock wrapping; no persisted-schema change, no config change.

## Validation plan
- Phase 1 characterization gate: `uv run pytest tests/agent/workflow -q` (Plan Phase 1, AC-3).
- Full sequence per `rules/toolchain.md` at batch end: `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` (diff coverage >= 90% on changed `scripts/` lines via the row 08 test).

## Completion criteria
Connection opened `check_same_thread=False`; every listed connection operation serialized behind one lock; `interrupt_when` lock-free; characterization suite unchanged green.

## Out of Scope
- Offloading call sites (rows 02-07); `SQLiteHelper` internals; startup/shutdown-thread callers (REQ-003 keeps sync methods); `ToolCallRecorder` protocol changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Internal `self._op_lock` and `check_same_thread=False` at connect; the listed connection operations are serialized behind the single lock; `interrupt_when` stays lock-free; public sync API unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Characterization gate green: `uv run pytest tests/agent/workflow -q` 255 passed (`-p no:randomly`, 2026-12-22 rerun); per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`). Batch-end full run + diff-cover: first run failed only on the row 10 loop-guard race; the rerun passed, exit 0, 2026-12-22, captured at `/tmp/opencode/full_gate4.log`, recorded in row 10. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Row 09 owns the Threading boundary text. |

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
- **Requirement ID**: REQ-001; REQ-003
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `scripts/agent/workflow/state_store.py`
