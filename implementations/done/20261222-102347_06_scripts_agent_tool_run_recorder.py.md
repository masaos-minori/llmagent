## Goal

Run the round-exec audit append off the event loop on the row 04 dedicated executor, matching the
already-offloaded serialization events in the same module (REQ-004).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): depends on row 04; consumed by the `tool_runner.py` call site (row 07)

## Assumptions
- `_record_round_exec` (~143) stays a synchronous def: `tests/agent/test_tool_run_recorder.py:18,79` imports and sync-calls it; REQ-007 requires that suite unchanged.
- `async def _record_round_serialization_events` (~80) already offloads per event via `asyncio.to_thread`; its existing structure is not changed.

## Design decisions
- Keep the sync def; the offload happens at the awaited call site in `tool_runner.py` (`await asyncio.to_thread(_record_round_exec, ...)`, row 07), and the append inside executes on the row 04 single worker in FIFO order — same reconciliation as rows 04/05. Rejected: `async def` writer — breaks the pinned sync test call.
- Event building stays in this module; only the append path moves to the executor.

## Alternatives considered
- Leaving `_record_round_exec` on the loop while its sibling async function is offloaded: rejected — the plan row explicitly targets this asymmetry (append on loop next to offloaded events).

## Implementation
### Target file
`scripts/agent/tool_run_recorder.py`

### Procedure
- No body change required if the row 04 executor routing in `append_event` already covers the append; verify the module calls `append_event` (verified, ~line 63 usage via import at 30). No signature change.
- If the plan's "becomes awaitable offload" is implemented, do it as the call-site `await asyncio.to_thread(...)` in row 07; record in this row that the module itself is unchanged beyond the call-site contract note.

### Method
Verification row: confirm the append now executes on the dedicated executor through row 04; add no new code here unless the executor accessor requires an import update.

### Details
- Module size 6170 B.
- `tests/agent/test_tool_run_recorder.py` sync pins must pass unchanged.

## Compatibility considerations
- `tests/integration/test_shell_audit_correlation.py`, `tests/agent/test_dedup_audit_correlation.py` unchanged green (REQ-007).
- mcpcallrev006 targets the same file for a label literal at different functions; judged compatible (Plan Assumptions, Step 8b).

## Security considerations
N/A.

## Rollback considerations
None expected beyond reverting an import change; behavior is restored by reverting rows 04/07.

## Validation plan
- `uv run pytest tests/agent/test_tool_run_recorder.py -q` and the audit-correlation integration tests (`-m integration` run per `rules/toolchain.md`).
- Row 08 ordering test covers round-exec append arrival order.

## Completion criteria
Round-exec appends from turn-path call sites execute on the dedicated executor in submission order; the pinned suite passes unchanged.

## Out of Scope
`_record_round_serialization_events` restructuring; DAG bucket labels (mcpcallrev006); writer signatures.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Verification row, no body change: `append_event` import confirmed (:30, used ~63); the round-exec append executes on the row 04 dedicated executor through the awaited row 07 call site (`run_store_call` deviation, see row 02); sync def preserved per Assumptions. |
| 2 | Add or update tests per Validation plan | N/A | — | — | This row adds no tests; row 08 covers round-exec arrival order. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | `tests/agent/test_tool_run_recorder.py` green unchanged (within the `tests/agent` confirmation run, 6434 passed, `-p no:randomly`, 2026-12-22); audit-correlation integration pins green (568 passed targeted `-m integration` run); per-file gates green. Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Related target files**: `scripts/agent/tool_run_recorder.py`
