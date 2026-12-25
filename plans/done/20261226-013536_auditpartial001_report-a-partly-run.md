## Goal
- A maintenance job that may have taken effect before failing is answered `append_unknown`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Making a multi-stream purge atomic and the deletion rules.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Every job exception maps to `store_refused`.

## Reason for Change
See the source Issue.

## Implementation Intent
Raise a typed error from a job after its first effect and map it to `append_unknown`.

## Requirements
- `REQ-001`: A purge, export, or backup that fails after an effect is not answered `store_refused`.
- `REQ-002`: A job that fails before any effect is still refused.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Modify the file to define the partial-effect error. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/audit_store/maintenance_protocol.py` (checked in Step 2) | `tests/audit_store/test_maintenance_partial_effect.py` | Verified |
| `scripts/audit_store/retention.py` | Modify the file to raise it when a purge fails after a commit. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/audit_store/retention.py` (checked in Step 2) | `tests/audit_store/test_maintenance_partial_effect.py` | Verified |
| `scripts/audit_store/maintenance_export.py` | Modify the file to raise it when an export fails after creating its file. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/audit_store/maintenance_export.py` (checked in Step 2) | `tests/audit_store/test_maintenance_partial_effect.py` | Verified |
| `scripts/audit_store/maintenance_backup.py` | Modify the file to raise it when a backup fails after publishing its generation. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/audit_store/maintenance_backup.py` (checked in Step 2) | `tests/audit_store/test_maintenance_partial_effect.py` | Verified |
| `scripts/audit_store/writer_server.py` | Modify the file to map it to `append_unknown` and log the cause type. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/audit_store/writer_server.py` (checked in Step 2) | `tests/audit_store/test_maintenance_partial_effect.py` | Verified |
| `tests/audit_store/test_maintenance_partial_effect.py` | Create the new file to cover failures before and after an effect. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/audit_store/` (checked in Step 2) | itself | Verified |
| `docs/41_db/db_10_audit_store.md` | Modify the file to state the failure answer of a partly run job. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/41_db/db_10_audit_store.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/maintenance_resolve.py` | Its only effect is the append itself, so it needs no change. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A purge, export, or backup that fails after an effect is not answered `store_refused`.
- `AC-2` (`REQ-002`): A job that fails before any effect is still refused.

## Tests
- `REQ-001`: `uv run pytest tests/audit_store -q -n logical`.
- `REQ-002`: `uv run pytest tests/audit_store -q -n logical`.

## Documentation Impact
Maintenance socket failure behavior.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_export.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_backup.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/writer_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_partial_effect.py` | Create | Low | N/A | N/A | not applicable |
| `docs/41_db/db_10_audit_store.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- The reply code set is closed, so `append_unknown` is reused.
- A purge batch that only counted a blocked row also counts as an effect (conservative).

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/audit_store/maintenance_protocol.py` (REQ-001).
2. **Phase 2**
   - [x] Change `scripts/audit_store/retention.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [x] Change `scripts/audit_store/maintenance_export.py` (REQ-001, REQ-002).
4. **Phase 4**
   - [x] Change `scripts/audit_store/maintenance_backup.py` (REQ-001, REQ-002).
5. **Phase 5**
   - [x] Change `scripts/audit_store/writer_server.py` (REQ-001).
6. **Phase 6**
   - [x] Change `tests/audit_store/test_maintenance_partial_effect.py` (REQ-001, REQ-002).
7. **Phase 7**
   - [x] Change `docs/41_db/db_10_audit_store.md` (REQ-001).
8. **Phase 8**
   - [x] Run the validation plan (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/audit_store -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: An operator sees `outcome unknown` for a failure that changed little. → **Mitigation**: The documented follow-up is to check before repeating.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |
| 5 | Phase 5 | Completed |  |  |  |
| 6 | Phase 6 | Completed |  |  |  |
| 7 | Phase 7 | Completed |  |  |  |
| 8 | Phase 8 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010724_auditpartial001_report-a-partly-run.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-013536
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `scripts/audit_store/retention.py`, `scripts/audit_store/maintenance_export.py`, `scripts/audit_store/maintenance_backup.py`, `scripts/audit_store/writer_server.py`, `tests/audit_store/test_maintenance_partial_effect.py`, `docs/41_db/db_10_audit_store.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/retention.py` | 2 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/retention.py` | 2 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_export.py` | 3 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/maintenance_export.py` | 3 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/maintenance_backup.py` | 4 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/maintenance_backup.py` | 4 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/audit_store/writer_server.py` | 5 | AC-1 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_maintenance_partial_effect.py` | 6 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/audit_store/test_maintenance_partial_effect.py` | 6 | AC-1, AC-2 | `tests/audit_store/test_maintenance_partial_effect.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/41_db/db_10_audit_store.md` | 7 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-013543 -->
