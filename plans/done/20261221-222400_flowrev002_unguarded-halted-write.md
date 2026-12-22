## Goal
- Make the prep-failure `halted` write in `WorkflowEngineAdapter._run_turn_entry` best-effort (guarded, logged) so a `sqlite3.Error` from that write can never replace the routed `WorkflowHaltError`, mask the original `prepared_exc`, or leave the `tasks` row `pending` without a halt outcome.

## Priority
Medium

## Scope
- **In-Scope**: guarded `except Exception` around the prep-failure `update_task_status(task.task_id, "halted")` call (log with task id and target status, mirror `_record_exit_status`'s posture and noqa justification format); a failure-injection test asserting the halt still routes.
- **Out-of-Scope**: the threading route of this write (flowrev001 decides where it executes, not how it fails); `execute_turn`'s typed handler list; the status table schema; the engine's own terminal writes; the halt taxonomy.
- **Dependencies**: the landed wfreview007 contract (archived issue, `issues/done/`) that locked the halted-status write this fix must guarantee under DB failure. No ordering `Depends on` bullet: it is already landed. Overlap with flowrev001 on the same file/function judged compatible (see Assumptions; Step 8b).

## Background
The adapter's prep-failure branch (`_run_turn_entry`, `except Exception as prepared_exc`) calls `self._state_store.update_task_status(task.task_id, "halted")` unguarded and then raises `WorkflowHaltError(...) from prepared_exc`. `execute_turn` handles only `WorkflowTimeoutError`, `WorkflowHaltError`, `WorkflowStageFailure`, `CancelledError` (`scripts/agent/workflow_engine_adapter.py` lines 180-196), so a DB error from the write escapes raw. The sibling `_record_exit_status` already writes the same table under a guarded `except Exception` with a noqa comment stating the best-effort contract.

- Adversarial correction (Step 3a, this pass): flowrev001 landed, so the write is now `await run_store_call(self._state_store.update_task_status, task.task_id, "halted")` (`scripts/agent/workflow_engine_adapter.py:243-245`; `scripts/shared/store_offload.py:32` runs it on the single store worker and re-raises the worker's exception unchanged). The guard wraps that awaited call, and `except Exception` still lets `asyncio.CancelledError` propagate. `execute_turn`'s typed handlers are at `:179-196`. The `finally` block calls `_record_exit_status(exit_reason, task)` (`:209`), which writes the same `halted` status a second time and logs `Failed to update task status for task %s to %s` on failure: after the guard, a DB fault produces two attempts, and the injection test must tell the two log lines apart, so the guard's own message must differ from that one.

## Problem
A DB fault in the prep-failure write masks `prepared_exc`, skips halt routing and `_handle_workflow_halt`, records `error_kind` as the DB exception class name, and leaves the `tasks` row `pending` — an undocumented outcome diverging from the workflow status table docs.

## Reason for Change
Two entry points to the same status write must not have different failure contracts; the correct posture already exists in the same file.

## Implementation Intent
Wrap the awaited `run_store_call(... update_task_status ..., "halted")` in a guarded `except Exception` that logs the write failure with its own message (`Failed to record halted status for task %s after turn-entry failure: %s`, distinct from `_record_exit_status`'s text) and still raises `WorkflowHaltError` from `prepared_exc`. Status-before-raise ordering stays on the success path.

## Requirements
- `REQ-001`: The prep-failure `halted` write is attempted first and, when it raises, is caught, logged with the task id and target status, and never replaces the raised `WorkflowHaltError`.
- `REQ-002`: `WorkflowHaltError` keeps the original `prepared_exc` chained (`from prepared_exc`); `execute_turn`'s typed handler list is unchanged.
- `REQ-003`: A failure-injection test proves: with `update_task_status` raising, `execute_turn` completes through the halt path with `error_kind` `workflow_halted` (not the DB class name), the cause chain is `prepared_exc`, and the write failure is logged.
- `REQ-004`: The existing halted-contract test (`TestEntryWorkFailureIsNotRetried`) and the status-write accounting tests pass unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify: guard the prep-failure halted write in `_run_turn_entry` with a logged best-effort `except Exception` mirroring `_record_exit_status` | The unguarded write lets a `sqlite3.Error` escape the typed handlers and skip halt routing | REQ-001; REQ-002 | `scripts/agent/workflow_engine_adapter.py` `_run_turn_entry` (`except Exception as prepared_exc` → `self._state_store.update_task_status(task.task_id, "halted")` → `raise WorkflowHaltError(... ) from prepared_exc`); guard pattern in `_record_exit_status` (`except Exception ... noqa: BLE001 — ... best-effort; failure must not abort the turn`) (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: add a prep-failure injection test next to `TestEntryWorkFailureIsNotRetried` using the existing mock-store pattern | No test injects a failure into this write today | REQ-003 | `tests/agent/test_orchestrator.py` `TestEntryWorkFailureIsNotRetried` (class at line 908) and the mock-store `update_task_status` accounting pattern (`mock_store.update_task_status = MagicMock()`, call-args assertions near lines 2932-2981) (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | halted-status contract wording stays accurate (docs impact check); describes adapter-recorded `halted` outcomes | REQ-004 |
| `issues/done/20261103-134148_wfreview007_docs-turn-status-table-vs-adapter-halt-write.md` | the landed contract this fix guarantees under failure | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): with `update_task_status` raising in the prep-failure branch, the emitted exception is `WorkflowHaltError` (cause `prepared_exc`), and a log line (the guard's own message, not the `_record_exit_status` one) names the failed status write with the task id.
- `AC-2` (REQ-002): `execute_turn` reports `error_kind` `workflow_halted` and runs `_handle_workflow_halt`; the typed handler list is untouched.
- `AC-3` (REQ-004): `TestEntryWorkFailureIsNotRetried` and the status-write accounting tests pass unchanged.

## Tests
- New injection test in `tests/agent/test_orchestrator.py` (REQ-003): side-effecting mock store whose `update_task_status` raises `sqlite3.OperationalError` for the `"halted"` write in a failing prep path; assert routed halt, cause chain, `error_kind`, and captured log record.
- Targeted run (no full-suite run, per the Issue's testing expectation): `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow -q`.

## Documentation Impact
N/A: the workflow docs' halted-status description already states the intended outcome; this change guarantees it under DB failure without new content (Issue Documentation Impact, verified against `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` in Step 2).

## Assumptions
- The unguarded branch was not an intentional distinction from `_record_exit_status` (Issue Unresolved Questions: treat the guard as intended posture unless the owner objects; the recommended path proceeds with the guard).
- Step 8b overlap judgment with the active flowrev001 plan (same function, `workflow_engine_adapter.py`): compatible — flowrev001 changes where the write executes (off-loop), this Plan changes how it fails (guarded); neither changes the other's aspect. Step 8b overlap on `tests/agent/test_orchestrator.py` with the active replrev003 plan (partial-text derivation split): compatible — that plan rewrites partial-text pins, this Plan adds a halt-injection test class; no shared assertions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none (Issue Unresolved Questions resolved by the recommended guard posture) | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A (Path A) | N/A (Path A) | not applicable (rsynced) |

## Design
Consumer check (Path A direct verification): `_run_turn_entry` is private with one caller (`async def execute_turn`, verified by grep in Step 3); no public API, constant, or schema changes, so no `scan_change_consumers.py` seed applies beyond the file itself. Predictable fallout check: module size `scripts/agent/workflow_engine_adapter.py` 18858 B < 32768 B gate (no split row); no covered instruction file gains text; pinned counts — the existing mock-store tests assert status-write call args on success paths only, unaffected by the added guard on the failure path; no tool inventory or generated-block change. Design decision: mirror `_record_exit_status`'s guard exactly (log + continue to raise), no new helper and no taxonomy change per the Issue's AI Implementation Instruction. Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation; suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines.

## Implementation steps
1. **Phase 1: Guard the write**
   - [ ] Add the logged best-effort guard around the prep-failure halted write in `_run_turn_entry` (`REQ-001`; `scripts/agent/workflow_engine_adapter.py`).
2. **Phase 2: Failure-injection test**
   - [ ] Add the injection test asserting halt routing, cause chain, `error_kind`, and the log record (`REQ-003`; `tests/agent/test_orchestrator.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow -q` and `uv run python tools/run_validation_gates.py` (fast mode) (`REQ-004`; `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` (deploy is the user's decision, approval gate; prerequisite: the change is committed and pushed first; the running agent restarts at deploy) (`REQ-004`; `scripts/agent/workflow_engine_adapter.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Unit (failure injection) + characterization | `uv run pytest tests/agent/test_orchestrator.py tests/agent/workflow -q` | New test passes; existing halt-contract tests unchanged |
| Whole Plan | Fast gates (scripts change) | `uv run python tools/run_validation_gates.py` | All mapped gates Pass |

## Risks
- **Risk**: swallowing a store failure could hide a real workflow-DB outage → **Mitigation**: the guard logs task id, target status, and the exception (same posture as `_record_exit_status`), and the halt routing keeps the turn's outcome observable; no silent skip.
- **Risk**: the injection test couples to mock-store internals and could drift with flowrev001's offload of the same call → **Mitigation**: assert on observable outcomes (raised type, cause chain, `error_kind`, log record), not on threading internals; the two Plans' assertions stay independent.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Guard the write (`scripts/agent/workflow_engine_adapter.py`) | Completed | — | 20261222-175430 |  |
| 2 | Phase 2: Failure-injection test (`tests/agent/test_orchestrator.py`) | Completed | — | 20261222-175430 |  |
| 3 | Phase 3: Verification and deployment hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-174214_1_scripts_agent_workflow_engine_adapter.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-020058_flowrev002_unguarded-halted-write.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-222400
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes; unguarded site verified in `_run_turn_entry` | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py` injection test | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-2 | `tests/agent/test_orchestrator.py` injection test | Explicit in issue |
| REQ-003 | Issue Required Changes (injection test) | `tests/agent/test_orchestrator.py` | 2 | AC-1; AC-2 | itself | Explicit in issue |
| REQ-004 | Issue Acceptance Criteria (`TestEntryWorkFailureIsNotRetried`) | `tests/agent/test_orchestrator.py` | 3 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-174214 -->
