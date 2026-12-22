## Goal

Give `agent.tool_audit` the dedicated single-worker append executor required by REQ-004: every
turn-path Writer append executes on that worker in FIFO submission order, so the event loop never
runs an append and gathered groups cannot scramble Writer arrival order.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): the executor is consumed by rows 03 (via `append_event`), 05, 06, 07

## Assumptions
- `append_event` currently performs the blocking client exchange directly (verified `def append_event`, tool_audit.py ~210); the typed `AuditUnavailableError` and the 5 s `TimeoutError` semantics come from `audit_store.client`/`SocketWriter` and must not change (`scripts/audit_store/socket_writer.py`, `scripts/audit_store/ipc_protocol.py` are reference files, not modified).
- The sync call sites of `append_event` outside the enumerated turn-path writers (`audit_approval` via `tool_approval.py`, `audit_stage_completed`, `audit_event_emitter.py`, `repository_gateway.py`, `commands/session_title.py`) keep their current behavior; they are not enumerated in REQ-004 and are not target rows.

## Design decisions
- Reconciliation of REQ-004 wording with REQ-007 test pins: the writer functions stay synchronous defs. Evidence pins: `tests/agent/test_tool_run_recorder.py:79` (`_record_round_exec(...)` sync call), `tests/integration/test_shell_audit_correlation.py:252` (`record_tool_exec(...)` sync call), `tests/agent/test_tool_preparation.py` imports and sync-calls `_commit_intent`/`_record_pending_state`, `test_orchestrator.py` patches `audit_workflow_start` with sync `MagicMock`. Making the writers `async def` would break these pinned suites. Instead, the append itself is routed to the dedicated executor: a sync `append_event` submits the blocking core exchange to the single-worker executor and awaits its result (FIFO preserved; the blocking work leaves the loop when the caller is itself an offloaded worker call), plus an async variant `append_event_async` (new) that `await loop.run_in_executor(_APPEND_EXECUTOR, core)` for already-async call sites (`record_transport_failure`).
- Lock-free rule to avoid self-deadlock: the blocking core never submits to the executor while running on the executor itself; only outer call paths submit.

## Alternatives considered
- Making the five REQ-004 writers `async def`: rejected per the test-pin evidence above (REQ-007 conflicts).
- Bare `asyncio.to_thread` per append: rejected (Plan D3) — the default multi-worker pool scrambles arrival order.
- Relying on `SocketWriter`'s existing `threading.Lock`: rejected — that serializes socket exchanges but does not restore submission order across a default pool.

## Implementation
### Target file
`scripts/agent/tool_audit.py`

### Procedure
- Add a module-level `ThreadPoolExecutor(max_workers=1, thread_name_prefix="audit-append")` (the dedicated executor) and expose an accessor for other agent modules.
- Split `append_event` into a blocking core (client exchange, unchanged failure semantics) plus a sync public wrapper that submits the core to the executor and returns its result; add `async def append_event_async(...)` that awaits `run_in_executor` on the same executor.
- Keep `audit_workflow_start`, `audit_approval`, `audit_stage_completed`, `audit_tool_exec`, `write_round_exec` as sync defs calling the public sync `append_event`.

### Method
Internal refactor plus one new async helper; no public sync signature changes.

### Details
- Exceptions from the executor future must propagate unchanged (`AuditUnavailableError`, `TimeoutError`) at the same call sites (AC-4d).
- `record_transport_failure` (`tool_result_audit.py`, row 05) switches from `asyncio.to_thread` (default executor) to `append_event_async` (new) per AC-4.
- Module size 20253 B, ample headroom.

## Compatibility considerations
- `tests/agent/test_tool_audit.py` passes unchanged (REQ-007): same observable events, same typed failures; only the executing thread changes.
- Non-enumerated sync call sites keep current blocking behavior on their caller thread (out of scope).

## Security considerations
N/A.

## Rollback considerations
Single-file revert; consumers (rows 05-07) must be reverted first if they already import the new helper.

## Validation plan
- `uv run pytest tests/agent/test_tool_audit.py -q`.
- Row 08 asserts executor thread identity for `record_transport_failure` (AC-4) and FIFO arrival for a gathered group.
- Batch-end full sequence per `rules/toolchain.md`.

## Completion criteria
Dedicated single-worker executor owned by `tool_audit`; all turn-path appends execute on it; arrival order equals submission order; `record_transport_failure` no longer uses the default executor; failure semantics unchanged.

## Out of Scope
`SocketWriter`/`audit_store` internals; non-turn-path sync call sites; writer function signatures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Module-level `_APPEND_EXECUTOR` (`max_workers=1`, prefix `audit-append`, :217) with accessor `append_executor()` (:220); sync `append_event` submits the blocking core to the worker and awaits its result; `append_event_async` added; sync writer entry points unchanged; `AuditUnavailableError`/`TimeoutError` propagate at the same call sites. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the pins live in row 08. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Audit pins green in the `tests/agent` confirmation run (6434 passed, `-p no:randomly`, 2026-12-22); audit-correlation integration pins green in the targeted `-m integration` run (568 passed); per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`). Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Requirement ID**: REQ-004
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `scripts/agent/tool_audit.py`
