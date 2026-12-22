## Goal

Move the engine's turn-path `StateStore` writes off the event loop: every store call in `run`
and `_run_stage` is awaited through `asyncio.to_thread`, so a busy workflow DB cannot stall the
loop (REQ-002, AC-2).

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): depends on row 01's serialization lock being in place

## Assumptions
- `async def run` and `async def _run_stage` are the only callers of these store methods on the loop (verified call sites: `update_task_status` "running"/"halted"/"failed"/"completed", `begin_stage_if_new`, `finish_attempt` x5, `record_artifact`).
- The engine's retry/lease logic only needs the operation result, not the executing thread; awaiting the offload preserves within-turn write ordering (sequential awaits, same pattern as `scripts/agent/turn_persistence.py`).

## Design decisions
- Offload at the async call site with `await asyncio.to_thread(self._store.<op>, ...)`: store methods stay sync (REQ-003), and the default executor is acceptable for store writes because the row 01 lock serializes them (Plan Assumptions).
- Do not convert `run`/`_run_stage` internals to run on a worker thread as a whole: only the store calls are offloaded; the orchestration logic stays on the loop.

## Alternatives considered
- Per-method async store API: rejected (Plan D2, REQ-003).
- Running the whole engine coroutine on a worker: rejected — mixes loop-bound scheduling with blocking work and breaks the engine's await structure.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
- Wrap each `self._store.<op>(...)` call inside `run` and `_run_stage` with `await asyncio.to_thread(self._store.<op>, ...)`.
- Add `import asyncio` if not already present.

### Method
Call-site wrapping only; no control-flow changes; exception behavior unchanged (`to_thread` propagates the same exceptions).

### Details
- Affected call sites (verified 20261222, re-verify line positions before implementing since they drift): `run` status writes (around line 243-254), `_run_stage` `begin_stage_if_new` (~347), `finish_attempt` (~364, 376, 384, 395, 404), `record_artifact` (~406).
- Keep line length <= 88 (`rules/toolchain.md`/`rules/coding.md`); wrap long `await` expressions accordingly.

## Compatibility considerations
- Characterization tests `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` must pass unchanged (REQ-007): observable behavior identical, only the executing thread changes.
- No module-size risk (17719 B, call-site awaits add < 1 KB).

## Security considerations
N/A.

## Rollback considerations
Single-file revert of the call-site wraps; depends on row 01 remaining or being reverted together (the lock is harmless without offload).

## Validation plan
- `uv run pytest tests/agent/workflow -q` (characterization gate).
- New row 08 thread-identity test covers each offloaded operation (AC-2).
- Batch-end full sequence per `rules/toolchain.md` (`run_validation_gates.py --full --only pytest,diff-cover`).

## Completion criteria
Every listed store call in `run`/`_run_stage` is awaited via `asyncio.to_thread`; characterization suites unchanged green; row 08 thread-identity assertions pass.

## Out of Scope
Store lock/`check_same_thread` change (row 01); startup-thread recovery (`recover_stale_attempts` is out-of-scope per Plan Scope); audit appends (rows 04-07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | 11 call sites in `run` and `_run_stage` wrapped with `await run_store_call(...)`. Deviation: the procedure cited `asyncio.to_thread`; the landed mechanism is the dedicated single-worker `store-offload` executor (`scripts/shared/store_offload.py`, plan row 11) because completion order must be observable (FIFO); owner decision recorded in memo3, plan amended with row 11. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the pins live in row 08. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Characterization gate green: `uv run pytest tests/agent/workflow -q` 255 passed (`-p no:randomly`); per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`). Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Requirement ID**: REQ-002
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 2026-12-22 10:23:47 JST
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
