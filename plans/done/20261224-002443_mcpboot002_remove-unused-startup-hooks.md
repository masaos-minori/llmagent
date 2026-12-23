## Goal
- The startup flow holds only the common checks and the `server_checks` hook.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Behavior changes not named in the requirements; every other file.
- **Dependencies**: N/A: none.

## Background
- Server modules pass only `declared_tools` and `server_checks`; three stages are never executed and `StageOutcome` is local.

## Problem
Unused surface in the security startup flow.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the unused hooks, parameter, stage enum, and result type while keeping check ids, messages, and posture content.

## Requirements
- `REQ-001`: `run_startup_validation` has no `schema_checks`, `dependency_checks`, `tool_capability_checks`, or `policy_version` parameter, and `StartupStage`, `EXECUTED_STAGES`, `StageOutcome` are gone.
- `REQ-002`: Postures, check ids, messages, log lines, and stop-on-failure behavior are unchanged for every server.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/security/startup_flow.py` | Modify: run the three common checks, then `server_checks` only if none failed, and delete the unused hooks, parameter, stages, mapping, and result type. | No server uses them. | REQ-001, REQ-002; AC-1, AC-2 | rg run_startup_validation scripts/mcp_servers: only declared_tools and server_checks (checked in Step 2) | `tests/shared/test_security_startup_flow.py` | Verified |
| `tests/shared/test_security_startup_flow.py` | Modify: delete tests of removed members and keep or add tests for order, stop-on-failure, and the raising-hook result. | They test removed members. | REQ-001, REQ-002; AC-1, AC-2 | TestStageOrdering, TestStageOutcome (checked in Step 2) | `tests/shared/test_security_startup_flow.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/security/posture_contract.py` | Keeps the posture policy_version field | REQ-002 |
| `tests/mcp_servers/test_config_isolation_import.py` | Replaces run_startup_validation with a lambda | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n -e StartupStage -e StageOutcome -e EXECUTED_STAGES -e schema_checks -e dependency_checks -e tool_capability_checks scripts tests` finds nothing.
- `AC-2` (`REQ-002`): Server health posture tests pass unchanged, and a failed common check still skips `server_checks`.

## Tests
- `tests/shared/test_security_startup_flow.py`
- `tests/mcp_servers/test_posture_gate_characterization.py`
- `tests/mcp_servers/test_posture_gate_start_path.py`
- `tests/mcp_servers/shell/test_shell_health_posture.py`
- `tests/mcp_servers/mdq/test_mdq_health_posture.py`

## Documentation Impact
None.

## Assumptions
- No server plans to add the removed hooks.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/security/startup_flow.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/shared/test_security_startup_flow.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Keep the strings `common_security_validation` and `server_security_validation`, the `server.stage_error` check id, `FLOW_VERSION`, and `DEFAULT_POLICY_VERSION`.

## Implementation steps
1. **Phase 1: Code, tests, and generated data**
   - [ ] Apply the source, test, tool, and generated-reference rows. (REQ-001, REQ-002; `scripts/shared/security/startup_flow.py`, `tests/shared/test_security_startup_flow.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Changed modules | Unit/Integration | `uv run pytest tests/shared/test_security_startup_flow.py tests/mcp_servers/test_posture_gate_characterization.py tests/mcp_servers/test_posture_gate_start_path.py tests/mcp_servers/shell/test_shell_health_posture.py tests/mcp_servers/mdq/test_mdq_health_posture.py` | All pass | Not run at plan time |
| Repository | Regression | `uv run pytest` | No new failure | Not run at plan time |
| scripts, tests | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No new finding, all contracts kept | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A gate outcome changes silently → **Mitigation**: Server posture tests cover every server

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and generated data | Completed | — | 20261224-021722 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004145_01_scripts_shared_security_startup_flow.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235342_mcpboot002_remove-unused-startup-hooks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-002443
- **Evidence revision**: 25ba11b7aa566557f84eba6a9a532a95ba7d2eb2
- **Related target files**: `scripts/shared/security/startup_flow.py`, `tests/shared/test_security_startup_flow.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/security/startup_flow.py` | 1 | AC-1, AC-2 | `tests/shared/test_security_startup_flow.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/security/startup_flow.py` | 1 | AC-1, AC-2 | `tests/shared/test_security_startup_flow.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_security_startup_flow.py` | 1 | AC-1, AC-2 | `tests/shared/test_security_startup_flow.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_security_startup_flow.py` | 1 | AC-1, AC-2 | `tests/shared/test_security_startup_flow.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004145 -->
