## Goal
- Make the four remaining `scripts/agent` modules use `AGENT_LOG_PATH`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `scripts/rag` literals, other log files, the `shared/logger.py` docstring example.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- `orchestrator.py`, `bg_task_monitor.py`, `services/mcp_health.py` and `services/workflow_schema.py` spell the log path literally.

## Reason for Change
See the source Issue.

## Implementation Intent
Substitute the existing constant from `shared.logger`; its value equals the literal.

## Requirements
- `REQ-001`: Each of the four modules passes `AGENT_LOG_PATH`; path, logger names and construction scope are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify the `Logger(...)` path argument. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/orchestrator.py` `Logger(__name__, "/opt/llm/logs/agent.log")` (checked in Step 2) | N/A | Verified |
| `scripts/agent/bg_task_monitor.py` | Modify the `Logger(...)` path argument. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/bg_task_monitor.py` `Logger(__name__, "/opt/llm/logs/agent.log")` (checked in Step 2) | N/A | Verified |
| `scripts/agent/services/mcp_health.py` | Modify the `Logger(...)` path argument. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/services/mcp_health.py` `Logger(__name__, "/opt/llm/logs/agent.log")` (checked in Step 2) | N/A | Verified |
| `scripts/agent/services/workflow_schema.py` | Modify the `Logger(...)` path argument. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/services/workflow_schema.py` `Logger(__name__, "/opt/llm/logs/agent.log")` (checked in Step 2) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each of the four modules passes `AGENT_LOG_PATH`; path, logger names and construction scope are unchanged. `rg -F '"/opt/llm/logs/agent.log"' scripts/agent` matches nothing and `tests/agent` passes.

## Tests
- `REQ-001`: `rg -F '"/opt/llm/logs/agent.log"' scripts/agent` matches nothing and `tests/agent` passes.

## Documentation Impact
N/A: no behavior change.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/bg_task_monitor.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/mcp_health.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/workflow_schema.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- Substitute the existing constant from `shared.logger`; its value equals the literal.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/services/workflow_schema.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent -n logical -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A test patches the module logger by path. → **Mitigation**: The value is identical; run `tests/agent`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-221859 |  |
| 2 | Phase 2 | Completed | 20261225-221929 | 20261225-221929 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221339_01_scripts_agent_orchestrator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221339_02_scripts_agent_bg_task_monitor.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221339_03_scripts_agent_services_mcp_health.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221339_04_scripts_agent_services_workflow_schema.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210329_agentlog001_use-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221249
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/services/mcp_health.py`, `scripts/agent/services/workflow_schema.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/orchestrator.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/bg_task_monitor.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/mcp_health.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/workflow_schema.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221339 -->
