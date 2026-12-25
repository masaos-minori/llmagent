## Goal
- Delete REPL input and tool loop guard state that production code never reads or calls.

## Priority
Low

## Scope
- **In-Scope**: `ConversationState.is_processing`, `ReplInputLoop._input_coro`, `ReplInputController.set_state`, `PromptKind.MEMORY_DELETE`/`MEMORY_PRUNE`, `GUARD_HINT`, `TurnLoopState._round_tool_names`, `ToolLoopGuard._save_guard_hint`, and the tests that use them.
- **Out-of-Scope**: `InputRequest.prompt_kind` and `created_at`; interrupt state transitions.
- **Dependencies**: N/A: none

## Background
N/A: covered by Problem

## Problem
`Explicit in code`: `rg -n` over `scripts`, `tests`, and `docs` shows each listed name only at its definition, at write sites, or in tests. The production guard-hint path is `_record_guard_hint` to `_persist_guard_hint_payload`, which holds the same failure containment.

## Reason for Change
Dead state suggests a processing flag and memory-specific prompts that do not exist.

## Implementation Intent
Delete only; point tests at the production path.

## Requirements
- `REQ-001`: Remove the listed REPL items and correct the controller module docstring; input, Ctrl-C and shutdown behavior do not change.
- `REQ-002`: Remove the listed guard items; guard decisions and diagnostic-save containment do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context.py` | Delete `is_processing`. | Never read. | REQ-001; AC-1 | `scripts/agent/context.py` `ConversationState` (checked in Step 3) | `tests/agent/test_repl.py` | Verified |
| `scripts/agent/repl_input_loop.py` | Delete `_input_coro` and the two `is_processing` writes. | Never read. | REQ-001; AC-1 | `scripts/agent/repl_input_loop.py` `ReplInputLoop` (checked in Step 3) | `tests/agent/test_repl.py` | Verified |
| `scripts/agent/repl_input_controller.py` | Delete `set_state` and two `PromptKind` members; correct the docstring. | No caller or user. | REQ-001; AC-1 | `scripts/agent/repl_input_controller.py` `ReplInputController` (checked in Step 3) | `tests/agent/test_repl_input_controller.py` | Verified |
| `scripts/agent/tool_loop_guard.py` | Delete `GUARD_HINT`, `_round_tool_names`, `_save_guard_hint`. | No production user. | REQ-002; AC-1 | `scripts/agent/tool_loop_guard.py` `ToolLoopGuard` (checked in Step 3) | `tests/agent/test_tool_loop_guard.py` | Verified |
| `tests/agent/test_repl.py` | Observe the input task through the controller's `submit`; drop removed-state assertions. | It reads removed members. | REQ-001; AC-2 | `tests/agent/test_repl.py` `test_shutdown_during_input_cancels_input_coro` (checked in Step 3) | itself | Verified |
| `tests/agent/test_tool_loop_guard.py` | Exercise `_persist_guard_hint_payload` in the containment test. | It calls a removed method. | REQ-002; AC-2 | `tests/agent/test_tool_loop_guard.py` `TestSaveGuardHintContainment` (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl_error_handling.py` | Delete the `is_processing` mock settings. | The attribute is gone. | REQ-001; AC-1 | `tests/agent/test_repl_error_handling.py` `ctx.conv.is_processing` (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl_shutdown_machine.py` | Delete the `is_processing` mock setting. | The attribute is gone. | REQ-001; AC-1 | `tests/agent/test_repl_shutdown_machine.py` `ctx.conv.is_processing` (checked in Step 3) | itself | Verified |
| `tests/agent/test_repl_input_controller.py` | Use `PromptKind.TOOL_APPROVAL` in the orphaned-read test. | It uses a removed member. | REQ-001; AC-1 | `tests/agent/test_repl_input_controller.py` `test_destructive_request_is_refused_while_a_read_is_orphaned` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/maintenance_job_runner.py` | Submits its confirmation as `PromptKind.NORMAL`; unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): `rg -n 'is_processing|_input_coro|MEMORY_DELETE|MEMORY_PRUNE|GUARD_HINT\b|_save_guard_hint|_round_tool_names: set' scripts` returns nothing.
- `AC-2` (`REQ-001`, `REQ-002`): shutdown-during-input, cancelled-input, and guard-hint containment stay covered.

## Tests
- (`REQ-001`) The two input-task tests take the task from a `submit` wrapper.
- (`REQ-002`) Containment test on the persist step.

## Documentation Impact
Regenerate the generated reference tables and manifest where they change; no authored document needs an edit.

## Assumptions
- The Step 3 searches cover every consumer; no external code imports these names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/repl_input_loop.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/repl_input_controller.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/tool_loop_guard.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repl_error_handling.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repl_shutdown_machine.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_repl_input_controller.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B check: no `dataclasses.fields` consumer depends on `is_processing`; no document names a removed item outside generated tables.

## Implementation steps
1. **Phase 1: context.py**
   - [ ] Delete `is_processing`. (`REQ-001`; `scripts/agent/context.py`)
2. **Phase 2: repl_input_loop.py**
   - [ ] Delete `_input_coro` and the two `is_processing` writes. (`REQ-001`; `scripts/agent/repl_input_loop.py`)
3. **Phase 3: repl_input_controller.py**
   - [ ] Delete `set_state` and two `PromptKind` members; correct the docstring. (`REQ-001`; `scripts/agent/repl_input_controller.py`)
4. **Phase 4: tool_loop_guard.py**
   - [ ] Delete `GUARD_HINT`, `_round_tool_names`, `_save_guard_hint`. (`REQ-002`; `scripts/agent/tool_loop_guard.py`)
5. **Phase 5: test_repl.py**
   - [ ] Observe the input task through the controller's `submit`; drop removed-state assertions. (`REQ-001`; `tests/agent/test_repl.py`)
6. **Phase 6: test_tool_loop_guard.py**
   - [ ] Exercise `_persist_guard_hint_payload` in the containment test. (`REQ-002`; `tests/agent/test_tool_loop_guard.py`)
7. **Phase 7: test_repl_error_handling.py**
   - [ ] Delete the `is_processing` mock settings. (`REQ-001`; `tests/agent/test_repl_error_handling.py`)
8. **Phase 8: test_repl_shutdown_machine.py**
   - [ ] Delete the `is_processing` mock setting. (`REQ-001`; `tests/agent/test_repl_shutdown_machine.py`)
9. **Phase 9: test_repl_input_controller.py**
   - [ ] Use `PromptKind.TOOL_APPROVAL` in the orphaned-read test (`REQ-001`; `tests/agent/test_repl_input_controller.py`)

### Release units
**Unit**: remove-repl-state | **Phases**: 1, 2, 3, 4, 5, 6, 7, 8, 9 | **Reason**: definitions, writes and tests change together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit | `uv run pytest tests/agent -q` | Pass; diff coverage of changed lines meets the toolchain threshold | diff-cover: empty diff at plan time |

## Risks
- **Risk**: A consumer outside the searched paths uses a removed name. → **Mitigation**: mypy over `scripts/`, the full test suite, and the reference checks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | context.py | Completed | — | 20261225-174316 |  |
| 2 | repl_input_loop.py | Completed | — | 20261225-174316 |  |
| 3 | repl_input_controller.py | Completed | — | 20261225-174316 |  |
| 4 | tool_loop_guard.py | Completed | — | 20261225-174316 |  |
| 5 | test_repl.py | Completed | — | 20261225-174316 |  |
| 6 | test_tool_loop_guard.py | Completed | — | 20261225-174316 |  |
| 7 | test_repl_error_handling.py | Completed | — | 20261225-174316 |  |
| 8 | test_repl_shutdown_machine.py | Completed | — | 20261225-174316 |  |
| 9 | test_repl_input_controller.py | Completed | — | 20261225-174316 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-173311_01_scripts_agent_context.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-173311_02_scripts_agent_repl_input_loop.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-173311_03_scripts_agent_repl_input_controller.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-173311_04_scripts_agent_tool_loop_guard.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-173311_05_tests_agent_test_repl.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-173311_07_tests_agent_test_repl_error_handling.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261225-173311_08_tests_agent_test_repl_shutdown_machine.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261225-173311_09_tests_agent_test_repl_input_controller.py.md | 9 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164427_replstate001_remove-unused-repl-state.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-173105
- **Evidence revision**: b0385375f1c0d7755ca5a858f568e05ffcfc1b7a
- **Related target files**: `tests/agent/test_repl_input_controller.py`, `scripts/agent/context.py`, `scripts/agent/repl_input_loop.py`, `scripts/agent/repl_input_controller.py`, `scripts/agent/tool_loop_guard.py`, `tests/agent/test_repl.py`, `tests/agent/test_tool_loop_guard.py`, `tests/agent/test_repl_error_handling.py`, `tests/agent/test_repl_shutdown_machine.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/context.py` | 1 | AC-1 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/repl_input_loop.py` | 2 | AC-1 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/repl_input_controller.py` | 3 | AC-1 | `tests/agent/test_repl_input_controller.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/tool_loop_guard.py` | 4 | AC-1 | `tests/agent/test_tool_loop_guard.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_repl.py` | 5 | AC-2 | `tests/agent/test_repl.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_tool_loop_guard.py` | 6 | AC-2 | `tests/agent/test_tool_loop_guard.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_repl_error_handling.py` | 7 | AC-1 | `tests/agent/test_repl_error_handling.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_repl_shutdown_machine.py` | 8 | AC-1 | `tests/agent/test_repl_shutdown_machine.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/test_repl_input_controller.py` | 9 | AC-1 | `tests/agent/test_repl_input_controller.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-173311 -->
