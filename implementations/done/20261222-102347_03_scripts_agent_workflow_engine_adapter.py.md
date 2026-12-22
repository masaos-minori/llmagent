## Goal

Offload the adapter's turn-entry task creation/read, the exit-status write, and the halt write
from the event loop: `execute_turn` awaits them through `asyncio.to_thread` (REQ-002).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): depends on row 01 (store lock) and row 04 (audit executor routing inside `append_event`)

## Assumptions
- `_init_workflow_task` and `_record_exit_status` must stay synchronous defs: tests call them synchronously (`tests/integration/test_orchestrator_integration.py:744,769,794`, `tests/agent/workflow/test_adapter_store_ownership.py:109`); converting them to async defs would violate REQ-007.
- `test_orchestrator.py` patches `agent.workflow_engine_adapter.audit_workflow_start` with a plain `MagicMock` (sync call, e.g. `test_orchestrator.py:254`) — `audit_workflow_start` must stay a sync def (offload happens in row 04's `append_event` executor routing, not by making the writer async).

## Design decisions
- Offload at the async call sites in `execute_turn` with `await asyncio.to_thread(self._init_workflow_task, ...)` and `await asyncio.to_thread(self._record_exit_status, ...)`, keeping the private helpers sync (REQ-003/REQ-007 pins above).
- The halt write inside `async def _run_turn_entry` (`self._state_store.update_task_status(task.task_id, "halted")`) is wrapped with `await asyncio.to_thread(...)` at that call site.

## Alternatives considered
- Convert the private helpers to `async def`: rejected — pinned sync test callers and the `MagicMock` patch pattern require sync defs; also contradicts REQ-007 (suites pass unchanged).
- Offload only the store calls inside the helpers and keep appends on the loop: rejected — the plan requires every turn-path append off the loop; row 04's executor routing covers appends inside the helpers when they run on a worker thread.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
- At the `execute_turn` call sites of `_init_workflow_task` and `_record_exit_status`, add `await asyncio.to_thread(...)`.
- Wrap the `_run_turn_entry` halt write with `await asyncio.to_thread(self._state_store.update_task_status, ...)`.

### Method
Call-site wrapping only; helper signatures unchanged.

### Details
- Re-verify line positions before implementing (plan cites `execute_turn` ~116, `_run_turn_entry` ~206/233, `_record_exit_status` ~239, `_init_workflow_task` ~257; drift possible).
- `audit_stage_completed` call sites are out of this row's plan scope (not enumerated in REQ-004): do not convert.

## Compatibility considerations
- `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_adapter_store_ownership.py` must pass unchanged (REQ-007).
- flowrev002 (unguarded halted write) touches the same halt call site; this row only adds the `to_thread` wrap, the guard itself belongs to flowrev002 — implement flowrev001 first per the plan row order and keep the wrap compatible with a later guard addition at the same site.

## Security considerations
N/A.

## Rollback considerations
Single-file revert of the three call-site wraps.

## Validation plan
- `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow/test_adapter_guards.py tests/agent/workflow/test_adapter_store_ownership.py -q`.
- Row 08 thread-identity test covers the entry/exit writes; batch-end full sequence per `rules/toolchain.md`.

## Completion criteria
Entry create/read/audit-start and exit-status/halt writes execute off the loop; pinned tests unchanged green.

## Out of Scope
`audit_stage_completed`, startup/shutdown-thread paths, writer async signatures (row 04/05).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Two sites offloaded via `run_store_call` (deviation, see row 02): `_init_workflow_task` (~139) and the `_run_turn_entry` halt write (~243). Deviation: the procedure's third wrap (`_record_exit_status`) was not applied — the cancel-boundary status row must be committed before `CancelledError` propagates, so that write stays synchronous (owner decision, 2026-12-22; documented in the `docs/41_db/db_04` Threading boundary exception, row 09). |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the pins live in row 08. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Adapter pins green in the `tests/agent` confirmation run (6434 passed, `-p no:randomly`, 2026-12-22); per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`). Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Requirement ID**: REQ-002; REQ-004
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`
