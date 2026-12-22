## Goal
- A turn cancelled during turn-entry task creation records `halted` on the created task row.

## Priority
Medium

## Scope
- **In-Scope**: Cancellation accounting around the init await, the two cancellation tests, a new regression test, and the doc wording.
- **Out-of-Scope**: The cancel-boundary write route, `store_offload.py`, the engine, the store layer, and recovery timing.
- **Dependencies**: N/A: none. The flowrev002 work named by the Issue is completed.

## Background
`execute_turn` creates the task on the single store worker and binds `task` only after the await returns.

## Problem
A cancellation at that await leaves the row `pending` with no status write. Reproduced by blocking `audit_workflow_start` in the worker: status `pending`, writes `[]`. `_record_exit_status` ran and returned early because `task` was `None`. REPL Ctrl-C and shutdown both cancel this task.

## Reason for Change
The window is reachable in production, and two tests fail under load because of it.

## Implementation Intent
Let the submitted init finish before the cancellation propagates, so the existing synchronous boundary write has a task to mark.

## Requirements
- `REQ-001`: Owner decision (recommended option adopted): a cancellation at any point after the row is created records `halted`; a creation failure keeps `pending`.
- `REQ-002`: A cancellation during the init await records exactly one `halted` write and still raises `CancelledError`, also when cancel is requested twice.
- `REQ-003`: The boundary write stays synchronous and the event loop runs no store call.
- `REQ-004`: Both existing cancellation tests cancel on an `asyncio.Event` with a bounded wait, and a new test covers the init window.
- `REQ-005`: The doc states one outcome per cancellation window and matches the code on the preparation-failure write.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify `execute_turn` so a cancelled init await settles the submission, binds `task`, and re-raises. | `task` is unbound when the cancellation lands. | `REQ-001`, `REQ-002`, `REQ-003` | `execute_turn` init await and `_record_exit_status` early return; reproduction result above (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify the two cancellation tests and add the init-window test. | Both tests cancel after a fixed 0.05 s sleep. | `REQ-002`, `REQ-004` | `test_cancellation_records_halted_and_propagates`, `test_cancellation_halt_write_is_adapter_owned` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify the cancellation row of Task Status Transitions and the Status write failure note. | The row covers only a running stage, and the note says the preparation-failure write is unguarded. | `REQ-005` | Task Status Transitions table and note; guard in `_run_turn_entry` (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/store_offload.py` | Single-worker FIFO contract of `run_store_call`. | `REQ-003` |
| `scripts/agent/repl_input_loop.py` | Production cancellation path. | `REQ-001` |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Named threading exception that must stay true. | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-002`): The new test sees `calls == ['halted']`, status `halted`, and `CancelledError`, for single and double cancel.
- AC-2 (`REQ-003`): `_record_exit_status` is not wrapped in `run_store_call`.
- AC-3 (`REQ-004`): The file passes 3 times with `-n logical`, and the full suite passes 3 consecutive times.
- AC-4 (`REQ-004`): `test_failure_before_engine_start_keeps_pending` and the other status cases keep their outcomes.
- AC-5 (`REQ-005`): Docs gates and `tools/check_adr_invariant_matrix.py` report no new finding.

## Tests
- `REQ-002`: New test blocks the patched `audit_workflow_start` on a `threading.Event`, cancels, releases, and asserts. It must fail before the fix.
- `REQ-004`: The execute stage sets an `asyncio.Event`; the test awaits it with `asyncio.wait_for`.
- `REQ-002`: Full suite, coverage, and `diff-cover` per `rules/toolchain.md`.

## Documentation Impact
Required by `REQ-005`. Record the outcome and boundary only, no call sites.

## Assumptions
- Delaying cancellation by the remaining init time is acceptable: it is one queued store insert.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether every past full-suite failure came from this window. | Only the signature (`pending`, empty writes) matches. | Three full-suite runs after the fix. | False |
| UNK-02 | `diff-cover` baseline. | Not measured: another session holds uncommitted `scripts/` changes in this working tree. | Measure on a clean tree at implementation start; threshold per `rules/toolchain.md` section 7. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Wrap the init submission in a task and await it through `asyncio.shield`. On `CancelledError`, wait with `asyncio.wait` until the task is done, ignoring further cancellations, bind `task` from its result, then re-raise. If init raised, log it, leave `task` as `None`, and re-raise `CancelledError`. The existing `except` and `finally` then write `halted` synchronously. This also keeps the store open until the worker finishes. Event-loop teardown cancels every task, including the init task, so check `cancelled()` before reading its result. Re-raise the original `CancelledError` object. Rejected: keep `pending` (contradicts the Operational Notes); block the loop on the future (breaks the threading boundary); queue the write on the worker (breaks the synchronous boundary decision).

## Implementation steps
1. **Phase 1: Core change**
   - [ ] Settle the init submission on cancellation (REQ-001, REQ-002, REQ-003; `scripts/agent/workflow_engine_adapter.py`).
2. **Phase 2: Tests**
   - [ ] Event-synchronize the two tests and add the init-window test (REQ-002, REQ-004; `tests/agent/test_orchestrator.py`).
3. **Phase 3: Docs and verification**
   - [ ] Update the table row and the note (REQ-005; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).
   - [ ] Run the validation plan. Deploy hand-off to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (REQ-004; `scripts/agent/workflow_engine_adapter.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_orchestrator.py` | Unit | `uv run pytest tests/agent/test_orchestrator.py -n logical -q` three times | All pass |
| `scripts/agent/workflow_engine_adapter.py` | Regression | Full suite, coverage, and `diff-cover` per `rules/toolchain.md` | Pass at the threshold |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Consistency | `uv run python tools/run_validation_gates.py` and `uv run python tools/check_adr_invariant_matrix.py` | No new finding |

## Risks
- **Risk**: A hung init delays cancellation or shutdown. → **Mitigation**: The submission is a local SQLite write bounded by the busy timeout, and shutdown keeps its graceful window.
- **Risk**: A resumed task cancelled during fetch becomes `halted`. → **Mitigation**: Matches `REQ-001`; no production caller passes `existing_task_id`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core change | Completed | — | 20261222-224337 |  |
| 2 | Tests | Completed | — | 20261222-224337 |  |
| 3 | Docs and verification | Completed | — | 20261222-224337 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-220515_01_scripts_agent_workflow_engine_adapter.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261222-220515_03_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-152915_cancelrev001_cancellation-window-pending-task.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-214628
- **Evidence revision**: 9ea62586a426042316ada1f405d678b259d7335c
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Issue verification results | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Issue verification results | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Issue verification results | `scripts/agent/workflow_engine_adapter.py` | 1, 3 | AC-2 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Issue verification results | `tests/agent/test_orchestrator.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Issue verification results | `tests/agent/test_orchestrator.py` | 2 | AC-3, AC-4 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Issue verification results | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 3 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-220515 -->
