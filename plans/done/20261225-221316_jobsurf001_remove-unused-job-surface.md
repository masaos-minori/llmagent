## Goal
- Remove the maintenance job members left over from the retired Memory commands.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The `progress` line of `/jobs status`, the `/jobs` commands.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
- Grant recording, progress recording, `register` overrides and three profiles have no production caller.

## Reason for Change
See the source Issue.

## Implementation Intent
Removal only narrows `register`: level, cancelability and write flag come from `profile_for`, so a caller can no longer lower an approval level. `_grants` (the decision `start` requires) stays. `record_grant` never approved a run, so no control is removed. `progress` stays for `/jobs status`. Owner decision: keep the `progress` line (recommended by the Issue).

## Requirements
- `REQ-001`: Remove `record_grant`, `grant`, `MaintenanceJob.grants`, `record_progress`, `running_writer`, the three `register` overrides and the `reindex`/`delete`/`import` profiles; `finish` uses `is_terminal`; docstrings are correct; approval, writer-slot, cancellation and terminal-state rules are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/maintenance_jobs.py` | Modify `MaintenanceJobRegistry`, `MaintenanceJob` and `OPERATION_PROFILES`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/services/maintenance_jobs.py`; `rg` finds no production caller (checked in Step 2) | `tests/agent/services/test_maintenance_jobs.py` | Verified |
| `tests/agent/services/test_maintenance_jobs.py` | Modify: retarget to declared profiles. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/services/test_maintenance_jobs.py` `record_progress`, `running_writer`, `delete` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify by regeneration. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` lists the module (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Remove `record_grant`, `grant`, `MaintenanceJob.grants`, `record_progress`, `running_writer`, the three `register` overrides and the `reindex`/`delete`/`import` profiles; `finish` uses `is_terminal`; docstrings are correct; approval, writer-slot, cancellation and terminal-state rules are unchanged. Tests use `checkpoint`, `purge`, `vacuum`, `stats`, `health`, `rebuild`, `prune`, `retention`; the writer slot is asserted through `JobConflictError`.

## Tests
- `REQ-001`: Tests use `checkpoint`, `purge`, `vacuum`, `stats`, `health`, `rebuild`, `prune`, `retention`; the writer slot is asserted through `JobConflictError`.

## Documentation Impact
Regenerate the generated API reference.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.
- Overlap with dbfields001 on the generated reference is compatible: each regenerates it after its own change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/maintenance_jobs.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_maintenance_jobs.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- Removal only narrows `register`: level, cancelability and write flag come from `profile_for`, so a caller can no longer lower an approval level. `_grants` (the decision `start` requires) stays. `record_grant` never approved a run, so no control is removed. `progress` stays for `/jobs status`. Owner decision: keep the `progress` line (recommended by the Issue).

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/agent/services/maintenance_jobs.py`, `tests/agent/services/test_maintenance_jobs.py` (REQ-001).
2. **Phase 2**
   - [ ] Update `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (REQ-001).
3. **Phase 3**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/services/test_maintenance_jobs.py tests/agent/commands -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A retargeted test loses an approval or conflict assertion. → **Mitigation**: Keep one test per existing behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | 20261225-222515 |  |
| 2 | Phase 2 | Completed | — | 20261225-222515 |  |
| 3 | Phase 3 | Completed | 20261225-222526 | 20261225-222526 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-221405_01_scripts_agent_services_maintenance_jobs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-221405_03_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210328_jobsurf001_remove-unused-job-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-221316
- **Evidence revision**: 4c886ee7a2d5aae395f0e1d5813a2f67e7faf283
- **Related target files**: `scripts/agent/services/maintenance_jobs.py`, `tests/agent/services/test_maintenance_jobs.py`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/maintenance_jobs.py` | 1 | AC-1 | `tests/agent/services/test_maintenance_jobs.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/services/test_maintenance_jobs.py` | 1 | AC-1 | `tests/agent/services/test_maintenance_jobs.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-221405 -->
