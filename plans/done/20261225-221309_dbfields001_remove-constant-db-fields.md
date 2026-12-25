## Goal
- Remove the constant `DbStats.docs`/`chunks` fields and the unused `DbSessionOps` output port.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `DbHealth.wal_pages` (printed by `/session health` through `_report_job`; rejected), RAG statistics.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- `DbStats.docs` and `chunks` are literal zeros with no reader; `DbSessionOps._out` is only assigned.

## Reason for Change
See the source Issue.

## Implementation Intent
Delete the fields and the argument. `/session stats` builds its output from `sessions` and `messages` only, and its route returns `None`.

## Requirements
- `REQ-001`: `DbStats` has only `sessions` and `messages`.
- `REQ-002`: `DbSessionOps.__init__` takes only the context.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify `DbStats`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/services/models.py` `class DbStats` (checked in Step 2) | N/A | Verified |
| `scripts/agent/services/db_maintenance_service.py` | Modify the `DbStats(...)` construction. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/services/db_maintenance_service.py` `DbStats(docs=0, chunks=0` (checked in Step 2) | `tests/agent/services/test_db_maintenance_service.py` | Verified |
| `scripts/agent/commands/db_session_ops.py` | Modify `DbSessionOps.__init__`. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/agent/commands/db_session_ops.py` `self._out = out` has no reader (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the `DbSessionOps` construction. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/agent/commands/cmd_session.py` `DbSessionOps(self._ctx, self._out)` (checked in Step 2) | N/A | Verified |
| `tests/agent/services/test_db_maintenance_service.py` | Modify the stats assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/services/test_db_maintenance_service.py` `stats.docs, stats.chunks` (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify `DbStats` and `DbSessionOps` construction. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` `DbSessionOps(ctx, cmd._out)` (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_command_blocking_offload.py` | Modify the `DbSessionOps` construction. | REQ-002 requires it. | REQ-002 / AC-2 | `tests/agent/commands/test_command_blocking_offload.py` `DbSessionOps(ctx, cmd._out)` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regeneration. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` `class DbStats` row (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `DbStats` has only `sessions` and `messages`. The session command and DB maintenance tests pass.
- `AC-2` (`REQ-002`): `DbSessionOps.__init__` takes only the context. The session command and DB maintenance tests pass.

## Tests
- `REQ-001`: The session command and DB maintenance tests pass.
- `REQ-002`: The session command and DB maintenance tests pass.

## Documentation Impact
Regenerate the generated API reference.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/db_maintenance_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/commands/db_session_ops.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_db_maintenance_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/commands/test_command_blocking_offload.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B.
- Delete the fields and the argument. `/session stats` builds its output from `sessions` and `messages` only, and its route returns `None`.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/services/models.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/services/test_db_maintenance_service.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Update `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-001).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/services/test_db_maintenance_service.py tests/agent/commands -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A result field is printed generically by `_report_job`. → **Mitigation**: Only `health` returns a result object here, and `DbHealth` is not changed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-222309 |  |
| 2 | Phase 2 | Completed | — | 20261225-222309 |  |
| 3 | Phase 3 | Completed | 20261225-222336 | 20261225-222336 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221359_01_scripts_agent_services_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221359_02_scripts_agent_services_db_maintenance_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221359_03_scripts_agent_commands_db_session_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221359_04_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221359_08_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_dbfields001_remove-constant-db-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221309
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/db_maintenance_service.py`, `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/services/test_db_maintenance_service.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/models.py` | 1 | AC-1 | `tests/agent/services/test_db_maintenance_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/db_maintenance_service.py` | 1 | AC-1 | `tests/agent/services/test_db_maintenance_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/db_session_ops.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_db_maintenance_service.py` | 1 | AC-1 | `tests/agent/services/test_db_maintenance_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/commands/test_command_blocking_offload.py` | 1 | AC-2 | `tests/agent/commands/test_command_blocking_offload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221359 -->
