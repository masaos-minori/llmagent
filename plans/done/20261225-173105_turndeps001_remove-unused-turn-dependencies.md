## Goal
- Remove the constructor parameters and members of `AuditEventEmitter` and `BgTaskMonitor` that production code never uses.

## Priority
Medium

## Scope
- **In-Scope**: The four unused emitter parameters, the duplicate `format_session_id` static method, the monitor's `ctx`, `on_discard`, `register`, `_identities`, the orchestrator call sites, and the monitor tests.
- **Out-of-Scope**: `ConversationStateManager` and `LlmTurnExecutor` callbacks.
- **Dependencies**: N/A: none

## Background
N/A: covered by Problem

## Problem
`Explicit in code`: the emitter stores `diagnostic_store`, `tracer`, `on_error`, `on_first_turn` without reading them; first-turn handling is in `ConversationStateManager` and audit refusal is reported by `Orchestrator._execute_turn` and the append path. The monitor stores `ctx` and `on_discard` without reading them; `register` is called only by one test file.

## Reason for Change
The signatures suggest responsibilities the classes do not have.

## Implementation Intent
Delete only. Keep the module-level `format_session_id`; identity comes from `bind_task_identity` only.

## Requirements
- `REQ-001`: Remove the unused emitter parameters and the duplicate static method.
- `REQ-002`: Remove the unused monitor parameters, `register`, and `_identities`; failure counting, notification, and log text do not change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/audit_event_emitter.py` | Delete four parameters, their members, the static method, and unused imports. | Nothing reads them. | REQ-001; AC-1 | `scripts/agent/audit_event_emitter.py` `AuditEventEmitter.__init__` (checked in Step 3) | `tests/agent/test_lifecycle_audit_best_effort.py` | Verified |
| `scripts/agent/bg_task_monitor.py` | Delete `ctx`, `on_discard`, `register`, `_identities`, `_identity_of` registry branch; correct the class docstring. | Production never uses them. | REQ-002; AC-2 | `scripts/agent/bg_task_monitor.py` `BgTaskMonitor` (checked in Step 3) | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Verified |
| `scripts/agent/orchestrator.py` | Drop the removed arguments from both constructor calls. | Signatures change. | REQ-001, REQ-002; AC-1 | `scripts/agent/orchestrator.py` `Orchestrator.__init__` (checked in Step 3) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Update construction calls; move identity tests to `bind_task_identity`. | It uses the removed members. | REQ-002; AC-2 | `tests/agent/test_orchestrator_bg_failure_threshold.py` `TestTypedRegistration` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/conversation_state_manager.py` | Keeps the used `on_discard` and `on_first_turn`; unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `_on_first_turn` or `_diagnostic_store` match remains in `scripts/agent/audit_event_emitter.py`.
- `AC-2` (`REQ-002`): no `_identities` match remains in `scripts/agent`; type, instance, session and generation stay tested through `bind_task_identity`.

## Tests
- (`REQ-001`) Existing emitter and orchestrator tests.
- (`REQ-002`) Grouping by type and identity content tests use `bind_task_identity` and `new_task_identity`.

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
| `scripts/agent/audit_event_emitter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/bg_task_monitor.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/orchestrator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_orchestrator_bg_failure_threshold.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B check: the only production constructor of both classes is `Orchestrator.__init__`; no document names the removed members. `tracer` and `on_error` stay in use by other collaborators.

## Implementation steps
1. **Phase 1: audit_event_emitter.py**
   - [ ] Delete four parameters, their members, the static method, and unused imports. (`REQ-001`; `scripts/agent/audit_event_emitter.py`)
2. **Phase 2: bg_task_monitor.py**
   - [ ] Delete `ctx`, `on_discard`, `register`, `_identities`, `_identity_of` registry branch; correct the class docstring. (`REQ-002`; `scripts/agent/bg_task_monitor.py`)
3. **Phase 3: orchestrator.py**
   - [ ] Drop the removed arguments from both constructor calls. (`REQ-001`; `scripts/agent/orchestrator.py`)
4. **Phase 4: test_orchestrator_bg_failure_threshold.py**
   - [ ] Update construction calls; move identity tests to `bind_task_identity`. (`REQ-002`; `tests/agent/test_orchestrator_bg_failure_threshold.py`)

### Release units
**Unit**: remove-turn-deps | **Phases**: 1, 2, 3, 4 | **Reason**: call sites and signatures change together.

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
| 1 | audit_event_emitter.py | Completed | — | 20261225-173649 |  |
| 2 | bg_task_monitor.py | Completed | — | 20261225-173649 |  |
| 3 | orchestrator.py | Completed | — | 20261225-173649 |  |
| 4 | test_orchestrator_bg_failure_threshold.py | Completed | — | 20261225-173649 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-173307_01_scripts_agent_audit_event_emitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-173307_02_scripts_agent_bg_task_monitor.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-173307_03_scripts_agent_orchestrator.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164426_turndeps001_remove-unused-turn-dependencies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-173105
- **Evidence revision**: b0385375f1c0d7755ca5a858f568e05ffcfc1b7a
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `scripts/agent/bg_task_monitor.py`, `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/audit_event_emitter.py` | 1 | AC-1 | `tests/agent/test_lifecycle_audit_best_effort.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/bg_task_monitor.py` | 2 | AC-2 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/orchestrator.py` | 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/orchestrator.py` | 3 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | 4 | AC-2 | `tests/agent/test_orchestrator_bg_failure_threshold.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-173307 -->
