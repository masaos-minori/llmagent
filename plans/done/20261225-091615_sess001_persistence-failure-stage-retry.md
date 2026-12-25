## Goal
- A failed conversation write ends the turn after one attempt, propagates as `ConversationPersistenceError`, and reaches the operator as the "turn not persisted" message, so no retry runs on a compensated history.

## Priority
High

## Scope
- **In-Scope**: classification and propagation of `ConversationPersistenceError` in the workflow engine retry loop, the workflow engine adapter (turn entry and execute stage) and the tool-round completion error path; regression tests; the workflow-engine documentation page.
- **Out-of-Scope**: retry policy values and settings; the compensation algorithm in `scripts/agent/turn_persistence.py`; retry behaviour for LLM failures, timeouts and other exceptions.
- **Dependencies**: `N/A: none`

## Background
The turn-persistence boundary compensates a failed write (deletes the turn's rows, restores history) and then raises `ConversationPersistenceError`, which subclasses `Exception`.

## Problem
The engine classifies the error as kind `exception` and retries. The retry runs on the restored history, which no longer holds the user message.

## Reason for Change
The turn can "succeed" with an answer to nothing and leave an assistant row without its user row. `database is locked` is a transient condition of normal operation.

## Implementation Intent
Treat the persistence error as terminal for the turn at every layer that currently converts or swallows it, and let it reach the existing handlers in `Orchestrator` and the REPL.

## Requirements
- `REQ-001`: the engine MUST NOT retry a stage that raised `ConversationPersistenceError`, whatever `retry_on` contains.
- `REQ-002`: the adapter MUST propagate the error unchanged from turn-entry preparation and from the execute stage, including when the attempt had already flagged a side effect.
- `REQ-003`: tool-round completion MUST NOT swallow the error when it is raised while another round exception is in flight.
- `REQ-004`: retry and halt behaviour for every other failure MUST stay as it is.
- `REQ-005`: the workflow documentation MUST state that a persistence failure is terminal and how the task row and turn result record it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | Modify `_run_stage_with_retry` to re-raise `ConversationPersistenceError` before the retry classification. | The generic `except Exception` branch retries it. | `REQ-001`, `REQ-004` / `AC-1`, `AC-4` | `scripts/agent/workflow/workflow_engine.py:294` `except Exception` in `_run_stage_with_retry` (checked in Step 2) | `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify `_run_turn_entry` and `_run_execute_attempt` to pass the error through instead of wrapping it in `WorkflowHaltError`. | Both wrap it, so the persistence handlers never run. | `REQ-002` / `AC-2`, `AC-3` | `scripts/agent/workflow_engine_adapter.py:275` generic wrap in `_run_turn_entry`; `:474` side-effect wrap in `_run_execute_attempt` (checked in Step 2; re-anchored this cycle) | `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify the `BaseException` path of `execute_all_tool_calls` so a persistence error from round completion propagates. | `except Exception` around completion logs and drops it, then the other exception is retried on the compensated history. | `REQ-003` / `AC-5` | `scripts/agent/tool_runner.py:565` `except BaseException`, `:569` `tool round completion failed` (checked in Step 3; re-anchored this cycle) | `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/workflow/test_persistence_failure_terminal.py` | Create end-to-end regression tests over a real engine, adapter, boundary and temporary databases. | No test drives a failing write through the engine. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-2`, `AC-3` | `rg -ln "WorkflowEngineAdapter" tests` lists no persistence-failure test (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_round_completion.py` | Modify to add the in-flight-exception case. | The swallow path has no test. | `REQ-003` / `AC-5` | `tests/agent/test_tool_round_completion.py:406` `pytest.raises(ConversationPersistenceError)` covers only the normal path (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify the retry rules and the Task Status Transitions table. | The page states that every failure kind in `retry_on` is retried and that turn-entry failures report `workflow_halted`. | `REQ-005` / `AC-6` | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md:81` and `:84` table rows; `:125` retry paragraph (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/turn_persistence.py` | Defines the error and the compensation that empties the turn (`_fail_from_error`). | `REQ-001` |
| `scripts/agent/orchestrator.py` | Existing `except ConversationPersistenceError` branch in `_execute_turn` that the propagated error reaches. | `REQ-002` |
| `scripts/agent/repl_input_loop.py` | `_guarded_turn` writes the "turn not persisted" message and compensation status. | `REQ-002` |
| `scripts/agent/context_payload.py` | `boundary.save_reduction` calls inside the execute stage; no handler swallows the error there. | `REQ-001` |
| `scripts/agent/tool_round_completion.py` | `complete_round` persists tool rows through the boundary. | `REQ-003` |
| `config/workflows/default.json` | `retry_on` is `exception`, three attempts. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a write failure during the execute stage calls the LLM exactly once and the engine records one execute attempt.
- `AC-2` (`REQ-002`): `execute_turn` raises `ConversationPersistenceError` for a failure at turn entry, in the execute stage, and in an execute attempt with the side-effect flag set.
- `AC-3` (`REQ-002`): after each of those failures the messages table holds no row of the turn, and the error is not passed to the workflow halt handler.
- `AC-4` (`REQ-004`): the existing tests in `tests/agent/workflow/` pass unchanged.
- `AC-5` (`REQ-003`): when round completion raises a persistence error while another exception is in flight, the persistence error propagates and carries the other one as `__context__`.
- `AC-6` (`REQ-005`): the documentation page states the terminal rule, and `tools/run_validation_gates.py` passes.

## Tests
- `tests/agent/workflow/test_persistence_failure_terminal.py` (`REQ-001`, `REQ-002`): failure at the user-row write; failure at the final-answer write; failure at the final-answer write with `attempt_side_effect` set; a non-persistence `RuntimeError` is still retried three times (`REQ-004`). Each case uses a temporary session database and a temporary workflow database, never `/opt/llm`.
- `tests/agent/test_tool_round_completion.py` (`REQ-003`): in-flight exception plus failing completion write.

## Documentation Impact
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` MUST be updated (`REQ-005`): add the terminal rule to the retry description; in the status table record that an execute-stage persistence failure leaves the task `failed`, and that a turn-entry persistence failure leaves it `halted` while the turn's `error_kind` is `persistence`, not `workflow_halted`.

## Assumptions
- `Orchestrator._execute_turn` is the only caller of `execute_turn`, and the REPL is the only caller of `handle_turn` (`rg` over `scripts/`, Step 3).
- Overlap judgment: the ctxasm001 context-assembly Plan also targets `scripts/agent/tool_runner.py` (token limits). Compatible: its code is already in HEAD (commit 1350d356b), only its deployment step is open, and this Plan changes the failed-round path only.
- Decision D-1 (turn-entry task status): the adapter keeps its best-effort `halted` write and then re-raises. Rationale: the task row needs a terminal status and no engine run exists to write one; changing the status vocabulary is out of scope.
- Decision D-2 (side effect plus persistence failure): the persistence error wins over the side-effect halt, and the adapter logs a warning that a side-effecting tool was attempted. Rationale: both outcomes are terminal with no retry, so the only difference is the message. The history is already rolled back, so reporting the persistence failure is the accurate one; the warning keeps the side effect traceable, and the workflow database keeps the tool-call state row. Compensation itself is unchanged.
- Decision D-3 (swallow path): completion normally never replaces the round's exception; a persistence error is the one exception to that rule, because the turn has already been rolled back and no further attempt is valid.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Three tests in `tests/agent/test_tool_runner.py` fail at the evidence revision, before any change. | Cause was not investigated; they are not in `tools/known_test_failures_baseline.txt`. | Re-run before implementation; treat as pre-existing and file a separate issue if still failing. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/workflow_engine.py` | Modify | Medium: every turn runs through it; one added `except` clause | 12 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium: single caller, `Orchestrator` | 17 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Low: one branch of the failed-round path | 19 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/workflow/test_persistence_failure_terminal.py` | Create | Low: test only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/test_tool_round_completion.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low: documentation | 13 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: six files change.

Verification of the Issue (throwaway script with a real `WorkflowEngine`, `WorkflowEngineAdapter` and `TurnPersistence`, fault-injected in-memory session database, temporary workflow database):
- Execute-stage write failure: `execute_turn` returned success, the second LLM call saw a history without the user message, and only the assistant row remained. Confirmed.
- Turn-entry write failure: returned `workflow_halted`; the halt handler received `WorkflowHaltError`. Confirmed (the Issue labelled it `Strongly implied by code`).
- Additional finding, not in the Issue: with the side-effect flag set, the adapter converts the error to `WorkflowHaltError("stage execute halted: side effect attempted")`, so the persistence message is not shown either.
- Additional finding, not in the Issue (by reading): `execute_all_tool_calls` drops a persistence error raised while another exception is in flight.
- `turn_persistence.py`, named by the Issue as a target, needs no change.

Design decisions:
- Engine: `except ConversationPersistenceError: raise` next to the existing `except WorkflowHaltError: raise`. `run()` then writes `failed` once, and `_call_stage` still records the attempt with kind `exception`. The engine imports the class from `agent.turn_persistence`, which imports nothing from `agent.workflow`, so no cycle results (`lint-imports`: 10 contracts kept at plan time).
- Alternative rejected: a new `retry_on` setting or a shared "terminal error" base class. The Issue forbids new settings, and one class does not justify a hierarchy.
- Adapter: in `_run_turn_entry` re-raise after the status write; in `_run_execute_attempt` re-raise before the side-effect conversion.
- Tool runner: add `except ConversationPersistenceError: raise` above the generic handler inside the `BaseException` path.

Consumer scan: no signature, symbol or schema changes; not needed. Predictable fallout: all three `scripts/` files are under the 32768 B gate (18810, 21774, 22784 bytes); no tool, inventory, pinned count or generated block changes.

## Implementation steps
1. **Phase 1: Engine**
   - [ ] Add the re-raise clause in `scripts/agent/workflow/workflow_engine.py` (`REQ-001`, `REQ-004`).
2. **Phase 2: Adapter**
   - [ ] Update both wrap sites and add the side-effect warning in `scripts/agent/workflow_engine_adapter.py` (`REQ-002`).
3. **Phase 3: Tool round**
   - [ ] Add the re-raise clause in `scripts/agent/tool_runner.py` (`REQ-003`).
4. **Phase 4: Tests**
   - [ ] Create `tests/agent/workflow/test_persistence_failure_terminal.py` and confirm it fails without Phases 1-2 (`REQ-001`, `REQ-002`, `REQ-004`).
   - [ ] Add the swallow-path case to `tests/agent/test_tool_round_completion.py` (`REQ-003`).
5. **Phase 5: Documentation and verification**
   - [ ] Update `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (`REQ-005`).
   - [ ] Run ruff, mypy, lint-imports, `tests/agent`, coverage, and `tools/run_validation_gates.py`.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/workflow/test_persistence_failure_terminal.py` | Integration | `uv run pytest tests/agent/workflow/test_persistence_failure_terminal.py -q` | Pass; fails without the change | File absent; the equivalent throwaway script showed the defect |
| `tests/agent` and `tests/db` | Unit and integration | `uv run pytest tests/agent tests/db -n logical -q -m "not integration and not production_paths_allowed and not repo_scan"` | No new failure | 6552 passed, 3 failed (`tests/agent/test_tool_runner.py`, see UNK-01) |
| `scripts/agent` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No finding | `lint-imports`: 10 kept, 0 broken; ruff and mypy not run at plan time |
| changed lines | Coverage | `rules/toolchain.md` section 7 commands with `--fail-under=90` | At least 90% of changed lines | No `scripts/` diff against `master` at plan time, so no changed lines; full coverage run not executed |
| documentation | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run: no change yet |

## Risks
- **Risk**: an operator or script relied on `workflow_halted` for a turn-entry persistence failure. → **Mitigation**: the REPL is the only consumer and already has a dedicated persistence branch; the documentation row records the change.
- **Risk**: after a side-effecting tool ran, compensation removes the rows that record it, and the new message does not mention the tool. → **Mitigation**: warning log in the adapter (D-2); the workflow database keeps the tool-call state row. Changing what compensation keeps is out of scope.
- **Risk**: the new re-raise in the tool round hides the original round exception. → **Mitigation**: Python chains it as `__context__`; `AC-5` asserts that.
- **Risk**: another layer added later swallows the error again. → **Mitigation**: the end-to-end test asserts one LLM call and an empty turn, independent of the layer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Engine re-raise | Completed | — | 20261225-125432 |  |
| 2 | Adapter passthrough | Completed | — | 20261225-125432 |  |
| 3 | Tool-round passthrough | Completed | — | 20261225-125432 |  |
| 4 | Regression tests | Completed | — | 20261225-125432 |  |
| 5 | Documentation and verification | Completed | 20261225-122610 | 20261225-125411 | Documentation page agent_03_03 updated (document seq 06: retry bullet, failed row, turn-entry persistence vs workflow_halted row; documentation gates Pass). Plan-level verification: end-of-batch full run run_validation_gates.py --full --only pytest,diff-cover at 20261225-125328/125411 -> pytest Pass, diff-cover Pass (fail-under 90). One existing test updated to the new behavior: tests/agent/test_orchestrator.py test_entry_prep_user_append_failure_halts_and_compensates (old wrap behavior removed by REQ-002/D-1; now asserts ConversationPersistenceError propagation, on_error not called, compensation/history asserts kept) Post-archive git sync: git pull --rebase hit conflicts with upstream commit 36dccdead (fix(agent): end the turn when a conversation write fails), which implemented the same plan in another session with a divergent adapter path. Owner decision 2026-12-25: the eight conflicted files (workflow_engine.py, workflow_engine_adapter.py, tool_runner.py, test_orchestrator.py, test_persistence_failure_terminal.py, the agent_03_03 page, and the sess001/ctxtax001 plan rows) resolve to this batch's verified implementation (Decision D-1 halted-status write retained); the upstream duplicate procedure documents 20261225-102333_01..04,06 were deleted so implementations/done/ keeps one document set per implemented system. Re-verification after rebase (HEAD 0957dd25b): targeted run 165 passed (terminal + orchestrator + tool-round-completion tests); run_validation_gates.py --full --only pytest,diff-cover at 20261225-141047 -> pytest Pass (base master == HEAD post-rebase, so diff-cover reports N/A there; its Pass stands at the 20261225-135245 run that compared the 39-file batch diff against master); detect_stale_references clean on this plan's procedure documents |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-104104_01_scripts_agent_workflow_workflow_engine.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-104104_02_scripts_agent_workflow_engine_adapter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-104104_03_scripts_agent_tool_runner.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-104104_04_tests_agent_workflow_test_persistence_failure_terminal.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-104104_06_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-091615
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_runner.py`, `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/test_tool_round_completion.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; throwaway reproduction | `scripts/agent/workflow/workflow_engine.py` | 1 | AC-1, AC-4 | `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `scripts/agent/workflow/workflow_engine.py` | 1 | AC-1, AC-4 | `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_workflow_engine.py` | Explicit in issue |
| REQ-002 | Problem; Acceptance Criteria | `scripts/agent/workflow_engine_adapter.py` | 2 | AC-2, AC-3 | `tests/agent/workflow/test_persistence_failure_terminal.py`, `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-003 | tool_runner failed-round path (Step 3) | `scripts/agent/tool_runner.py` | 3 | AC-5 | `tests/agent/test_tool_round_completion.py`, `tests/agent/test_tool_runner.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes; throwaway reproduction | `tests/agent/workflow/test_persistence_failure_terminal.py` | 4 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_persistence_failure_terminal.py` | Confirmed by repository evidence |
| REQ-002 | Problem; Acceptance Criteria | `tests/agent/workflow/test_persistence_failure_terminal.py` | 4 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_persistence_failure_terminal.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `tests/agent/workflow/test_persistence_failure_terminal.py` | 4 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_persistence_failure_terminal.py` | Explicit in issue |
| REQ-003 | tool_runner failed-round path (Step 3) | `tests/agent/test_tool_round_completion.py` | 4 | AC-5 | `tests/agent/test_tool_round_completion.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 5 | AC-6 | `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-104104 -->
