## Goal
- Remove the background-failure turn pause, which no production path can enable.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- The only production construction, in `startup_component_init.py`, does not pass `pause_on_critical_failure`; `rg pause_on_critical scripts config deploy` hits only `orchestrator.py` and `bg_task_monitor.py`.
- `Orchestrator._tracer`, `_on_first_turn`, and `_pause_on_critical_failure` are assigned and not read.
- `OutputTag.WORKFLOW` is used only by the blocked-turn message, so it becomes unused with that block.

## Problem
An unreachable branch sits in the turn path.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the opt-in flag, pause state, blocked-turn branch and unread attributes; keep failure counting and notification.

## Requirements
- `REQ-001`: The pause flag, pause state and blocked-turn handling no longer exist.
- `REQ-002`: The unread orchestrator attributes and the orphaned `OutputTag.WORKFLOW` member are removed.
- `REQ-003`: Failure counting and user notification behave as before.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify: remove `pause_on_critical_failure`, the pause check in `handle_turn`, `_on_pause_blocked`, the unread attributes and the `OutputTag` import. | The branch is unreachable and the attributes are not read. | REQ-001, REQ-002; AC-1, AC-2 | rg pause_on_critical hits only orchestrator.py and bg_task_monitor.py (checked in Step 2) | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Verified |
| `scripts/agent/bg_task_monitor.py` | Modify: remove the flag, `_bg_pause_state`, `bg_pause_state`, `check_pause_state` and the pause mentions in docstrings and comments. | No production caller can populate the pause state. | REQ-001, REQ-003; AC-1, AC-3 | BgTaskMonitor._pause_on_critical_failure, on_task_done, notify_bg_failure_threshold (checked in Step 2) | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Verified |
| `scripts/agent/output_tags.py` | Modify: remove the `WORKFLOW` member. | Its only user is the removed blocked-turn message. | REQ-002; AC-2 | rg 'OutputTag.WORKFLOW' hits only Orchestrator._on_pause_blocked (checked in Step 2) | `tests/test_output_port.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: drop the `pause_on_critical_failure` helper parameter, the two pause-state tests and `TestHandleTurnPauseGuard`. | They exercise removed behavior. | REQ-001, REQ-003; AC-1, AC-3 | _make_orchestrator, TestHandleTurnPauseGuard (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Modify: remove `TestPauseResumePath` and the typed pause-state test, and reword the module docstring. | They assert only pause state. | REQ-001, REQ-003; AC-1, AC-3 | TestPauseResumePath, test_typed_pause_state_is_keyed_by_type (checked in Step 2) | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify: drop the `pause_on_critical_failure` parameter of `_make_orchestrator`. | The constructor no longer accepts it. | REQ-001; AC-1 | _make_orchestrator (checked in Step 2) | `tests/integration/test_orchestrator_integration.py` | Verified |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify: remove the pause diagram line, the pause bullets and the Known Limitations pause entry, and retitle the section to failure notification only. | It documents the removed feature. | REQ-001; AC-1 | rg -i pause in the document (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify: remove the sentence that new turns are rejected while tasks are paused and the pause half of the threshold bullet. | It documents the removed feature. | REQ-001; AC-1 | rg -i pause in the document (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_component_init.py` | Only production construction of Orchestrator. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg pause_on_critical scripts tests docs` and `rg bg_pause scripts tests docs` find nothing.
- `AC-2` (`REQ-002`): `rg 'OutputTag.WORKFLOW' scripts tests` and `rg -e 'self._tracer' -e 'self._on_first_turn' scripts/agent/orchestrator.py` find nothing.
- `AC-3` (`REQ-003`): The background-failure notification and counter tests pass.

## Tests
- tests/agent/test_orchestrator.py
- tests/agent/test_orchestrator_bg_failure_threshold.py
- tests/integration/test_orchestrator_integration.py

## Documentation Impact
agent_03_01 and agent_02 are updated. Generated references are unaffected (class summaries unchanged).

## Assumptions
- No external launcher constructs `Orchestrator` with the flag; `startup_component_init.py` is the only production construction.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/bg_task_monitor.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/output_tags.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_orchestrator_integration.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | Modify | Low | N/A | N/A | not applicable |
| `docs/23_agent/agent_02_runtime-architecture.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`handle_turn` calls `_execute_turn` directly (or the two are merged only if no test patches `_execute_turn`; tests do, so keep both). `BG_FAILURE_THRESHOLD` stays re-exported.

## Implementation steps
1. **Phase 1: Remove pause and tag**
   - [ ] Delete the flag, state, branch, unread attributes and tag member. (REQ-001, REQ-002, REQ-003; `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/output_tags.py`)
2. **Phase 2: Update tests and docs**
   - [ ] Delete pause tests and pause text. (REQ-001, REQ-003; `tests/agent/test_orchestrator.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/integration/test_orchestrator_integration.py`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_orchestrator.py tests/agent/test_orchestrator_bg_failure_threshold.py tests/integration/test_orchestrator_integration.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Counter reset on clean completion was asserted through pause tests → **Mitigation**: Keep the counter and notification tests and confirm a reset assertion remains on changed lines.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove pause and tag | Completed | — | 20261224-011423 |  |
| 2 | Update tests and docs | Completed | — | 20261224-011423 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003341_01_scripts_agent_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003341_02_scripts_agent_bg_task_monitor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003341_03_scripts_agent_output_tags.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003341_07_docs_23_agent_agent_03_01_turn-processing-flow-overview.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003341_08_docs_23_agent_agent_02_runtime-architecture.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234524_repl001_remove-unused-turn-pause.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001112
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/output_tags.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`, `tests/integration/test_orchestrator_integration.py`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md`, `docs/23_agent/agent_02_runtime-architecture.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/orchestrator.py` | 1 | AC-1, AC-2 | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/orchestrator.py` | 1 | AC-1, AC-2 | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/bg_task_monitor.py` | 1 | AC-1, AC-3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/bg_task_monitor.py` | 1 | AC-1, AC-3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/output_tags.py` | 1 | AC-2 | `tests/test_output_port.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator_bg_failure_threshold.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_orchestrator_bg_failure_threshold.py` | 2 | AC-1, AC-3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_orchestrator_integration.py` | 2 | AC-1 | `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | 2 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_02_runtime-architecture.md` | 2 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003341 -->
