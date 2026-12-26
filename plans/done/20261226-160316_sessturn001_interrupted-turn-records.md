## Goal
- Keep the record of a side-effecting turn when it is interrupted, and leave no orphan row when a cancel lands during a write.

## Priority
High

## Scope
- **In-Scope**: The abort paths of a turn (cancel and other escaping exceptions), completion of a cancelled tool round, cancel-safe persistence writes and compensation, and the documented atomicity guarantee.
- **Out-of-Scope**: Reverting side effects on disk; turn start and completion markers; the persistence-failure path, which keeps compensating the whole turn.
- **Dependencies**: N/A: none. The sessdoc001 Plan edits the same state model document and lands first.
  - **Depends on**: plans/20261226-160023_sessdoc001_session-spec-drift.md | phase all | both edit the Turn Persistence Boundary section

## Background
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md` keeps a turn that ran a side-effecting tool when it exceeds the context budget, and states that a whole turn commits or not.

## Problem
- Confirmed by reading code: `Orchestrator._execute_turn` in `scripts/agent/orchestrator.py` keeps a side-effecting turn only for the context-budget error. Its `except BaseException` branch calls `rollback_partial_turn` without checking the side-effect flag, so Ctrl-C removes the call and result of a completed delete or shell command.
- Confirmed by reading code: `turn_side_effect` is updated in `scripts/agent/workflow_engine_adapter.py` only after the execute stage returns. When the stage raises (cancel included), only `attempt_side_effect` is set, so a check of `turn_side_effect` alone would not work.
- Confirmed by reading code: on `asyncio.CancelledError`, `execute_all_tool_calls` in `scripts/agent/tool_runner.py` skips round completion, so results already collected are not persisted and declared calls stay unanswered in live history. `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` documents this exception.
- Confirmed (reproduced on `TurnPersistence` with a delayed repository): `scripts/agent/turn_persistence.py` marks the turn committed only after the worker thread returns, so a cancel during the first write leaves an uncompensated row.
- Confirmed by reading code: user, tool call, tool result, and final answer commit in separate transactions, so a killed process leaves a partial turn, contrary to the all-or-nothing statement in agent_04_01.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Finish a cancelled tool round with outcome-unknown rows, make every write and compensation run to completion before a cancel propagates, carry the side-effect flag on every exit, and keep a side-effecting turn on every abort path except a persistence failure.

## Requirements
- `REQ-001`: The turn side-effect flag MUST include the attempt flag also when the execute stage raises.
- `REQ-002`: A cancelled tool round MUST persist the collected results, the denials, and one synthesized row per unanswered declared call (outcome-unknown when dispatched, not-executed otherwise) before the cancellation propagates; a repeated cancel MUST NOT interrupt that completion.
- `REQ-003`: A boundary write or compensation that was started MUST finish before a cancellation propagates, and a finished write MUST count as committed.
- `REQ-004`: On an escaping exception, cancellation included, the orchestrator MUST keep the rows and history of a turn that ran a side-effecting tool and MUST roll back any other turn as today.
- `REQ-005`: The documents MUST state that a turn is atomic only against persistence failures and aborts without side effects, that a killed process can leave a partial turn which load repair pairs, and that a cancelled round is completed.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify `TurnPersistence.save`, `save_phase_grouped`, and `_compensate` to run shielded to completion. | A cancel leaves a committed row unmarked. | REQ-003 | `await asyncio.to_thread` then `_commit_write` (checked in Step 2) | `tests/agent/test_turn_persistence.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify `execute_all_tool_calls` to complete the round on `CancelledError` and re-raise. | Completion is skipped on cancel. | REQ-002 | `except asyncio.CancelledError: raise` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify `_execute_stage_fn` so that the flag is merged in a `finally` block. | A raising stage loses the flag. | REQ-001 | `turn_side_effect \|= ... attempt_side_effect` (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/orchestrator.py` | Modify the `except BaseException` branch of `_execute_turn`. | It rolls back without checking the flag. | REQ-004 | `rollback_partial_turn` call (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_turn_persistence.py` | Modify: cancel-during-write and cancel-during-compensation tests. | New behavior. | REQ-003 | Boundary tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_runner.py` | Modify: cancelled-round tests, replacing those that pin skipped completion. | The pinned behavior changes. | REQ-002 | Tests raising `asyncio.CancelledError` (checked in Step 3) | itself | Verified |
| `tests/agent/test_orchestrator.py` | Modify: interrupt tests through the orchestrator at each write point. | New behavior. | REQ-001, REQ-004 | Cancel tests around `CancelledError` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the Turn Persistence Boundary and Load-Time Orphan Repair sections. | They claim unconditional all-or-nothing. | REQ-005 | `a whole turn commits atomically or not at all` (checked in Step 2) | N/A: documentation only | Verified |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify the round-completion paragraph. | It documents the cancel exception. | REQ-005 | `A cancelled round ... is the one exception` (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_round_completion.py` | `complete_round` and `_synthesize_cancelled_rows` already build the needed rows. | REQ-002 |
| `scripts/agent/llm_turn_runner.py` | Order of the assistant row write and tool execution. | REQ-002 |
| `scripts/agent/repl_input_controller.py` | Ctrl-C cancels the turn task. | REQ-004 |
| `scripts/agent/services/session_restore.py` | Load repair for turns cut by a killed process. | REQ-005 |
| `tests/agent/test_tool_round_completion.py` | Completion contract that must still hold. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-004): Interrupting after a side-effecting tool keeps its call and result rows and history; interrupting a read-only turn removes the turn.
- `AC-2` (REQ-002): Cancelling during tool execution leaves every declared call answered in history and in the database.
- `AC-3` (REQ-003): Cancelling during any boundary write leaves no orphan row.
- `AC-4` (REQ-005): Both documents state the narrowed guarantee.

## Tests
- REQ-001: flag merged when the stage raises.
- REQ-002: cancel before dispatch, after dispatch, and a second cancel during completion.
- REQ-003: cancel during the first write, a grouped write, the final answer write, and compensation.
- REQ-004: side-effecting and read-only turns for cancel and for another exception.
- REQ-005: documentation gates.

## Documentation Impact
The state model and tool execution documents (REQ-005).

## Assumptions
- A preview call is not a side effect (existing rule in `tool_runner.py`).
- The next turn after a kept turn may follow tool rows without a final assistant answer, as the context-budget keep path already allows.
- Compatible overlap with the open mypy-cleanup Plans (tmagent003, tmagent005): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): partial turns after a crash are kept and the guarantee is narrowed; removing them at load would delete the only record of an effect. | N/A: decided | N/A: decided | False |
| UNK-02 | Owner decision taken (recommended option): a persistence failure still compensates the turn, because rows cannot be trusted to be complete; the audit store keeps the tool record. | N/A: decided | N/A: decided | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/turn_persistence.py` | Modify | High: every turn write | 9 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/tool_runner.py` | Modify | High: tool round | 19 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | 18 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/orchestrator.py` | Modify | Medium: abort path | 13 | High (97% single author) | not applicable (not deployed) |
| `tests/agent/test_turn_persistence.py` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_tool_runner.py` | Modify | Low | 17 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_orchestrator.py` | Modify | Low | 29 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 17 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Modify | Low | 8 | High (100% single author) | not applicable (not deployed) |

## Design
Shielded write: start the worker as a task, await it through `asyncio.shield`, and on `CancelledError` wait for the task, record the commit, and re-raise. This follows `_init_workflow_task_settled`.

Round completion on cancel: run `finish(ROUND_NOT_COMPLETED)` with the same settled pattern, then re-raise. A persistence error from completion propagates as today.

`scripts/agent/orchestrator.py` keeps the turn when `turn_side_effect` is set. The budget path is unchanged.

Consumer scan: `turn_boundary` is also used by `/compact`, which gains only the shielded write. Module size: `tool_runner.py` 23226 B and `workflow_engine_adapter.py` 23402 B, both below 32768 B.

## Implementation steps
1. **Phase 1: Cancel-safe writes**
   - [ ] Shield writes and compensation (REQ-003; `scripts/agent/turn_persistence.py`)
   - [ ] Complete a cancelled round (REQ-002; `scripts/agent/tool_runner.py`)
2. **Phase 2: Abort rule**
   - [ ] Merge the flag in `finally` (REQ-001; `scripts/agent/workflow_engine_adapter.py`)
   - [ ] Keep side-effecting turns (REQ-004; `scripts/agent/orchestrator.py`)
3. **Phase 3: Tests and documentation**
   - [ ] Add boundary tests (REQ-003; `tests/agent/test_turn_persistence.py`)
   - [ ] Replace the cancel-round tests (REQ-002; `tests/agent/test_tool_runner.py`)
   - [ ] Add orchestrator interrupt tests (REQ-001, REQ-004; `tests/agent/test_orchestrator.py`)
   - [ ] Update the state model (REQ-005; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)
   - [ ] Update the tool execution text (REQ-005; `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Turn paths | Unit/Integration | `uv run pytest tests/agent/test_turn_persistence.py tests/agent/test_tool_runner.py tests/agent/test_orchestrator.py tests/agent/test_tool_round_completion.py` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| Full suite | Regression | `uv run pytest tests/` | No new failure against `tools/known_test_failures_baseline.txt` | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: A second Ctrl-C can no longer abort a hung completion or write. → **Mitigation**: Both are bounded by the SQLite busy timeout and the tokenizer request timeout.
- **Risk**: Keeping a turn leaves a history that exceeds the budget. → **Mitigation**: The context assembly reduction still applies to kept rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Cancel-safe writes | Completed | — | 20261226-180940 |  |
| 2 | Abort rule | Completed | — | 20261226-180940 |  |
| 3 | Tests and documentation | Completed | — | 20261226-180940 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-180617_01_scripts_agent_turn_persistence.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-180617_02_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-180617_03_scripts_agent_workflow_engine_adapter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-180617_04_scripts_agent_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-180617_07_tests_agent_test_orchestrator.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-180617_08_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-180617_09_docs_23_agent_agent_06_01_tool-execution-and-approval-execution.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152538_sessturn001_interrupted-turn-records.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160316
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/turn_persistence.py`, `scripts/agent/tool_runner.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `tests/agent/test_turn_persistence.py`, `tests/agent/test_tool_runner.py`, `tests/agent/test_orchestrator.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Problem, fourth item | `scripts/agent/turn_persistence.py` | 1 | AC-3 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-002 | Problem, third item; Constraints | `scripts/agent/tool_runner.py` | 1 | AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-001 | Problem, second item | `scripts/agent/workflow_engine_adapter.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Problem, first item | `scripts/agent/orchestrator.py` | 2 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Problem, fourth item | `tests/agent/test_turn_persistence.py` | 3 | AC-3 | `tests/agent/test_turn_persistence.py` | Confirmed by repository evidence |
| REQ-002 | Problem, third item; Constraints | `tests/agent/test_tool_runner.py` | 3 | AC-2 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-001 | Problem, second item | `tests/agent/test_orchestrator.py` | 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-004 | Problem, first item | `tests/agent/test_orchestrator.py` | 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-005 | Problem, fifth item | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-4 | Documentation gates | Derived from confirmed evidence |
| REQ-005 | Problem, fifth item | `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | 3 | AC-4 | Documentation gates | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-180617 -->
