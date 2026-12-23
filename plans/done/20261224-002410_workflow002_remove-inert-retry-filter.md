## Goal
- The inert no-auto-retry filter is gone and the query alone defines replay directives.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- `reconstruct_replay_directives` selects `state='interrupted'`, while the filtered set contains only `outcome_unknown`; other uses are tests.

## Problem
An inert filter reads as a safety control.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Return the mapped rows directly, delete the three symbols, and correct the docstrings that name them.

## Requirements
- `REQ-001`: `_NO_AUTO_RETRY_STATES`, `_is_no_auto_retry`, and `_without_no_auto_retry` are removed.
- `REQ-002`: An `outcome_unknown` row is never reconstructed as a replay directive.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify: delete the three symbols and the unused imports, return the mapped rows, and restate the rule as a property of the `state='interrupted'` query. | The filter can never match. | REQ-001, REQ-002; AC-1, AC-2 | reconstruct_replay_directives WHERE state='interrupted' (checked in Step 2) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/mcp_call_recovery.py` | Modify: correct the module docstring that names `_is_no_auto_retry`. | Stale reference. | REQ-001; AC-1 | module docstring (checked in Step 2) | `tests/agent/test_mcp_call_recovery.py` | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify: correct the `_build_replay_directives` docstring that describes a store filter. | Stale text. | REQ-001; AC-1 | _build_replay_directives docstring (checked in Step 2) | `tests/agent/workflow/test_workflow_engine.py` | Verified |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify: delete the constructed-row filter test and drop the private-symbol assertions from the shared-constant gate test, keeping its empty-result assertion. | They test removed symbols. | REQ-001, REQ-002; AC-1, AC-2 | test_filter_drops_a_constructed_no_auto_retry_row (checked in Step 2) | `tests/agent/workflow/test_workflow_state_store.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/write_outcome.py` | Shared vocabulary still used by the engine and guard | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -e _NO_AUTO_RETRY_STATES -e _is_no_auto_retry -e _without_no_auto_retry scripts tests` finds nothing.
- `AC-2` (`REQ-002`): The query-level tests asserting no directive for an `outcome_unknown` row pass.

## Tests
- `tests/agent/workflow/test_workflow_state_store.py`
- `tests/agent/test_mcp_call_recovery.py`
- `tests/agent/workflow/test_workflow_engine.py`

## Documentation Impact
None.

## Assumptions
- `interrupted` stays outside `NO_AUTO_RETRY_OUTCOMES`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/mcp_call_recovery.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_workflow_state_store.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`state='interrupted'` excludes every member of the no-auto-retry set; the engine's separate unreplayable list still reads the shared constant.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/mcp_call_recovery.py`, `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_state_store.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/test_mcp_call_recovery.py tests/agent/workflow/test_workflow_engine.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A later change widens the query states → **Mitigation**: The retained query-level tests fail for an `outcome_unknown` row

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-015509 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004020_01_scripts_agent_workflow_tool_call_state_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004020_02_scripts_agent_mcp_call_recovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004020_03_scripts_agent_workflow_workflow_engine.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235211_workflow002_remove-inert-retry-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002410
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/mcp_call_recovery.py`, `scripts/agent/workflow/workflow_engine.py`, `tests/agent/workflow/test_workflow_state_store.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/workflow/tool_call_state_ops.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/workflow/tool_call_state_ops.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/mcp_call_recovery.py` | 1 | AC-1 | `tests/agent/test_mcp_call_recovery.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow/workflow_engine.py` | 1 | AC-1 | `tests/agent/workflow/test_workflow_engine.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/workflow/test_workflow_state_store.py` | 1 | AC-1, AC-2 | `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004020 -->
