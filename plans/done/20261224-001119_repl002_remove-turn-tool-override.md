## Goal
- Remove the per-turn `allowed_tools` override that production never sets.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after repl001 (same files).

## Background
- `Orchestrator.__init__` accepts `allowed_tools`, which production never passes; the workflow adapter wraps the engine run in `_tool_override`.
- `mode_classification.py` does not mention `allowed_tools`, although a docstring says a mode-classified list is in force.

## Problem
Dead parameter and a misleading docstring.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the constructor parameters and `_tool_override`, and correct the docstrings.

## Requirements
- `REQ-001`: Neither `Orchestrator` nor `WorkflowEngineAdapter` accepts or applies an `allowed_tools` override.
- `REQ-002`: A turn still reads the configured allow-list unchanged and halt routing is unaffected.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify: remove the `allowed_tools` parameter, its attribute and the adapter argument. | Production never passes it. | REQ-001; AC-1 | startup_component_init.py Orchestrator(...) call (checked in Step 2) | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: remove the parameter, `_tool_override`, its `with` scope and the unused `contextmanager` and `Iterator` imports, and correct the `_run_turn_entry` and `_prepare_turn_input` docstrings. | The override is always a no-op and the docstring claims a mode-classified list that does not exist. | REQ-001, REQ-002; AC-1, AC-2 | rg 'tool.allowed_tools' scripts: the only in-turn writer is _tool_override; mode_classification.py never writes it (checked in Step 2) | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: delete the override tests of `TestAllowedToolsOverride` and keep the halt test without the override argument. | The parameter is gone while halt routing still needs coverage. | REQ-001, REQ-002; AC-1, AC-2 | TestAllowedToolsOverride (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/integration/test_orchestrator_integration.py` | Modify: delete the two `allowed_tools` override tests. | The parameter is gone. | REQ-001; AC-1 | test_handle_turn_allowed_tools_override_applied and the restore test (checked in Step 2) | `tests/integration/test_orchestrator_integration.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -e '_tool_override' -e '_allowed_tools' scripts tests` finds no override reference.
- `AC-2` (`REQ-002`): The turn-entry halt test still sees `WorkflowHaltError` through `on_error` and an inactive workflow.

## Tests
- tests/agent/test_orchestrator.py
- tests/integration/test_orchestrator_integration.py

## Documentation Impact
None: `docs/` describes the configured allow-list only.

## Assumptions
- The pre-removal check found no in-turn writer of `ctx.cfg.tool.allowed_tools` besides the override itself.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/integration/test_orchestrator_integration.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Dedent the body of `_run_turn_entry` out of the removed `with` block; no other change.

## Implementation steps
1. **Phase 1: Remove override**
   - [ ] Delete the parameter and context manager and fix docstrings. (REQ-001, REQ-002; `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`)
2. **Phase 2: Update tests**
   - [ ] Remove override tests. (REQ-001, REQ-002; `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: removing the source symbols and updating their tests cannot pass validation separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/test_orchestrator.py tests/integration/test_orchestrator_integration.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A hidden in-turn writer of the allow-list was masked by the restore in `finally` → **Mitigation**: Search found none; config reload runs as a command between turns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove override | Completed | — | 20261224-011449 |  |
| 2 | Update tests | Completed | — | 20261224-011449 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003355_01_scripts_agent_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003355_02_scripts_agent_workflow_engine_adapter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-003355_03_tests_agent_test_orchestrator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-003355_04_tests_integration_test_orchestrator_integration.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234525_repl002_remove-turn-tool-override.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001119
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/workflow_engine_adapter.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/orchestrator.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1, AC-2 | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1, AC-2 | `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-2 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_orchestrator.py` | 2 | AC-1, AC-2 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/integration/test_orchestrator_integration.py` | 2 | AC-1 | `tests/integration/test_orchestrator_integration.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003355 -->
