## Goal

At the tool loop's async call sites, await the offloaded writers and store writes: intent gate,
pending/finalize `tool_call_state` writes, exec record, and round-exec record leave the loop
(REQ-002, REQ-004).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): depends on rows 01 (store lock), 04 (executor), 05/06 (writer call contract)

## Assumptions
- The private helpers `_commit_intent` (~90), `_record_pending_state` (~213), `_finalize_state` (~262) stay synchronous defs: tests import and sync-call them (`test_tool_runner.py:40-41,2692,3379`, `test_tool_preparation.py:24,514`); REQ-007 requires those suites unchanged.
- `recorder` is the `StateStore` (`scripts/agent/factory.py` `ctx.workflow.tool_call_recorder = store`), so its writes serialize through the row 01 lock when called from worker threads.
- `test_tool_runner.py:3581` patches `agent.tool_runner._record_round_exec` with a sync `MagicMock`; the patched function must remain sync-callable from the production call site as wrapped.

## Design decisions
- Keep sync defs, wrap at the async call sites with `await asyncio.to_thread(...)` (same reconciliation as rows 03-06, per REQ-007 pins). Per-call ordering inside a gathered group is preserved by sequential awaits and by the row 04 FIFO executor for appends (Plan Ordering contract).
- No whole-loop offload: only the store-write and append call sites move; scheduling/gather structure unchanged.

## Alternatives considered
- Converting the helpers to `async def`: rejected per the pinned sync test calls above.
- Using the default executor for appends inside the helpers: rejected — AC-4 requires the dedicated executor path (row 04).

## Implementation
### Target file
`scripts/agent/tool_runner.py`

### Procedure
- Wrap the helper invocations at their async call sites with `await asyncio.to_thread(...)`: the intent gate path that calls `record_tool_intent` (inside `_commit_intent` is unchanged; the async site calling `_commit_intent`), `_record_pending_state`, `_finalize_state`, `record_tool_exec` (~409), `_record_round_exec` (~594).
- If a helper's append must run on the dedicated audit executor, the async site awaits `tool_audit.append_event_async`-based submission per row 04; keep the helper's sync body calling the sync public `append_event` unchanged.

### Method
Call-site wrapping only; keep module growth minimal (~tens of lines).

### Details
- Module size 28129 B, ~4.6 KB headroom under the 32768 B gate: monitor with `uv run python tools/check_module_size.py` (Plan Risks).
- Re-verify call-site positions before implementing (plan cites intent gate ~113-115, `_run_group_calls` gather, state writes ~245/281, round-exec ~594; drift possible).

## Compatibility considerations
- `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_dedup_audit_correlation.py` unchanged green (REQ-007).
- mcpcallrev002 (`_emit_tool_result` logging), mcpcallrev003 (`_execute_with_dag` return shape) target the same file at different functions; judged compatible (Plan Assumptions, Step 8b). flowrev002 shares the halted-write call site via the adapter, not this file.

## Security considerations
N/A.

## Rollback considerations
Single-file revert of the call-site wraps.

## Validation plan
- `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_runner.py tests/agent/test_dedup_audit_correlation.py -q`.
- Row 08 covers gathered-group serialization and append arrival order (AC-4, REQ-005b/c).
- Batch-end full sequence per `rules/toolchain.md`, including `uv run lint-imports` (no new cross-layer imports).

## Completion criteria
All listed async call sites await offloaded executions; helpers remain sync-callable; pinned suites unchanged green; module size gate passes.

## Out of Scope
Helper signature changes; audit content changes; DAG scheduling changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | 9 async call-site wraps landed via `run_store_call` (deviation, see row 02): intent gate, `_record_pending_state`, `_finalize_state`, `record_tool_exec`, `_record_round_exec`; sync helper bodies unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the pins live in row 08 (the gathered-group submission-order pin covers this row). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Green in the `tests/agent` confirmation run (6434 passed, `-p no:randomly`, 2026-12-22); `check_module_size.py` green under the 32768 B gate (Plan Risks monitor); ruff, mypy, `check_docstrings.py` green. Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Related target files**: `scripts/agent/tool_runner.py`
