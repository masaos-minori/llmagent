## Goal

Make the two turn-path writer entries (`record_tool_intent`, `record_tool_exec`) execute off the
event loop through the row 04 dedicated executor, and route `record_transport_failure`'s append
through that executor instead of the default pool (REQ-004, AC-4).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): depends on row 04 (executor and `append_event` routing)

## Assumptions
- `record_tool_intent` (~42) and `record_tool_exec` (~93) stay synchronous defs: pinned sync test calls exist (`tests/integration/test_shell_audit_correlation.py:252`; `tests/agent/test_tool_preparation.py` via `_commit_intent` at `tool_runner.py:90`); REQ-007 requires the suites to pass unchanged.
- The offload therefore happens at the async call sites in `tool_runner.py` (row 07): `await asyncio.to_thread(record_tool_intent, ...)`; the append inside the writer lands on the row 04 single worker in FIFO order.

## Design decisions
- Keep sync defs; offload at async call sites (same reconciliation as row 03/04, per REQ-007 pins). Rejected: `async def` writers — breaks the pinned sync test calls.
- `record_transport_failure` is already `async def` (~123, `await asyncio.to_thread(...)` on the default executor): switch it to `await tool_audit.append_event_async(...)` so its append runs on the dedicated executor (AC-4 second clause).

## Alternatives considered
- Per-call `asyncio.to_thread` inside this module without the dedicated executor: rejected (Plan D3, AC-4 arrival order).
- Adding an async duplicate of each writer: rejected — two entry points with divergent failure semantics.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`

### Procedure
- No change to `record_tool_intent`/`record_tool_exec` bodies beyond importing the row 04 helper accessor if needed; the change is `record_transport_failure` replacing `asyncio.to_thread` with `await tool_audit.append_event_async(...)`.
- Keep `classify_completion_audit_failure` and the READ-path counted-and-reported exception unchanged.

### Method
Single call-site swap inside one async function; imports adjusted.

### Details
- `TimeoutError`/`AuditUnavailableError` must still surface at the same call sites (AC-4d).
- Module size 5739 B, ample headroom.

## Compatibility considerations
- `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_preparation.py`, `tests/integration/test_shell_audit_correlation.py` unchanged green (REQ-007).
- mcpcallrev002 targets the same file for a shared length constant at different functions; judged compatible (Plan Assumptions, Step 8b).

## Security considerations
N/A.

## Rollback considerations
Single-file revert of the `record_transport_failure` call swap.

## Validation plan
- `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_tool_preparation.py -q` and the audit-correlation integration test (`-m integration` run per `rules/toolchain.md`).
- Row 08 asserts `record_transport_failure` no longer uses the default executor.

## Completion criteria
`record_transport_failure` appends via the dedicated executor; intent/exec writers execute off the loop when called from async sites; failure semantics identical.

## Out of Scope
Writer signatures; `tool_runner` call sites (row 07); `audit_store` internals.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | `record_transport_failure` swapped from the default executor to the dedicated append worker via `append_executor()` (:148); the other bodies unchanged; `TimeoutError`/`AuditUnavailableError` still surface at the same call sites. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the pins live in row 08 (`test_transport_failure_offload_uses_the_dedicated_append_worker`). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Green in the `tests/agent` confirmation run (6434 passed, `-p no:randomly`, 2026-12-22); per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`). Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Related target files**: `scripts/agent/tool_result_audit.py`
