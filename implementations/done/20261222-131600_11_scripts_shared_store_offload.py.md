# Procedure 11 — `scripts/shared/store_offload.py`

## Goal

Document and verify the shared single-worker store executor module added to the frozen table by the
2026-12-22 fallout amendment: the landed module is the mechanism that makes the offload completion
order observable (REQ-005), and this row records it against the Plan.

## Scope
**Release unit**: N/A: no release unit (the Plan lists no release units)
- Execution order (memo3 Batch 7): verification row, run at batch end; the module landed during
  row 07 execution on 2026-12-22 before this row was added to the Plan by the fallout amendment,
  so this row verifies the landed module against the Plan rather than implementing it.

## Assumptions
- Mechanism decision (owner, 2026-12-22): a dedicated single-worker `ThreadPoolExecutor`
  (`thread_name_prefix="store-offload"`) replaces `asyncio.to_thread` at the turn-path call sites,
  because REQ-005 requires observable FIFO completion order; the default multi-worker pool makes
  completion order scheduling-dependent. Rows 02/03/05/06/07 call sites follow this decision.
- The module lives in `scripts/shared/` so the workflow modules and the agent modules share one
  worker instance; per-module workers would break the single global FIFO.
- Module contract as landed: `run_store_call` submits one synchronous callable to the dedicated
  worker and awaits the result; call sites must never run a store operation inside the worker
  (nested submit deadlock); exceptions propagate unchanged at the awaiting call site (AC-4d).

## Design decisions
- Verification row: confirm the landed module matches the documented contract and that the listed
  call sites use `run_store_call`; add no code here unless a mismatch is found.
- No shutdown API is in scope: the executor lives for the process lifetime like the audit append
  executor in `scripts/agent/tool_audit.py` (row 04).

## Alternatives considered
- Covering this row through row 07's procedure: rejected — `append_plan_work_items.py` requires one
  document per code row, and the module is a distinct target row after the amendment.
- Reverting the mechanism decision to `asyncio.to_thread`: rejected — it would undo the owner's
  decision and make the row 08 FIFO pins unobservable.

## Implementation
### Target file
`scripts/shared/store_offload.py`

### Procedure
- Verify the landed module against the Assumptions contract: single worker, prefix
  `store-offload`, `run_store_call` await-and-propagate shape, no operation runs inside the worker.
- Verify the call sites in rows 02/03/05/06/07 import and use `run_store_call` (no residual
  `asyncio.to_thread` store offloads in the turn path).

### Method
Read-only verification plus the test run; no production change expected.

### Details
- Call sites verified 2026-12-22: `scripts/agent/workflow/workflow_engine.py` (status writes),
  `scripts/agent/workflow_engine_adapter.py` (`_init_workflow_task`, `_run_turn_entry` halt write;
  the cancel-boundary `_record_exit_status` stays synchronous by decision),
  `scripts/agent/tool_runner.py` (intent gate, state writes, exec and round-exec records).

## Compatibility considerations
- Import layer contract (`skills/DESIGN.md` Shared Vocabulary): `agent` modules import
  `shared.store_offload`; `shared` imports nothing from `agent` — `lint-imports` must stay green.
- Row 10's determinism fix depends on this mechanism (guard increments land behind the executor
  await); no change here.

## Security considerations
N/A.

## Rollback considerations
Rolling back the mechanism decision requires re-amending the Plan and re-verifying rows
02/03/05/06/07/08/10 together; not a single-file revert.

## Validation plan
- Covered pins: `uv run pytest tests/agent/test_turn_path_write_offload.py -q` (row 08 suite pins
  thread identity and FIFO order through this module).
- Per-file gates: ruff (`format --check` + `check`), mypy, `check_docstrings.py`,
  `check_module_size.py`, `lint-imports`.
- Batch-end gate (shared with Batch 7): `uv run python tools/run_validation_gates.py --full --only
  pytest,diff-cover`, diff coverage >= 90%.

## Completion criteria
The landed module matches the documented contract, the row 08 pins are green, per-file gates are
green, and the shared batch-end run passes.

## Out of Scope
- The call-site files owned by rows 02/03/05/06/07; the test suite owned by rows 08 and 10.
- Executor shutdown or lifecycle management.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-22 | 2026-12-22 | Verification row: landed module matches the contract — single worker, prefix `store-offload` (:28), `run_store_call` await-and-propagate shape, no operation runs inside the worker. Call sites verified in rows 02/03/07 (11 engine, 2 adapter, 9 runner); no residual `asyncio.to_thread` store offloads on the turn path. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No test change in this row; the module is exercised through rows 02/03/07/08. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-22 | 2026-12-22 | Per-file gates green (ruff, mypy, `check_docstrings.py`, `check_module_size.py`, `check_workitem_structure.py --file`); `lint-imports` 10 kept. Batch-end full run + diff-cover: Pass, recorded in row 10. |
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
- **Workflow phase**: plan-to-implementation-procedure (amendment)
- **Requirement ID**: REQ-005
- **Source issue**: N/A: this row came from the fallout amendment recording the landed module, not from a new issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-221813_flowrev001_workflow-loop-sqlite-writes.md` (amended 2026-12-22, fallout class)
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-131600
- **Related target files**: `scripts/shared/store_offload.py`
