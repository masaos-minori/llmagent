## Goal
- Delete the unused `ConversationStateError`, `DbMaintenanceError`, and `ExportResult` types.

## Priority
Low

## Scope
- **In-Scope**: The three class definitions and the import they leave unused.
- **Out-of-Scope**: `scripts/audit_store` `ExportResult`; `ExportFormat`.
- **Dependencies**: N/A: none

## Background
N/A: covered by Problem

## Problem
`Explicit in code`: `rg -nw` over `scripts`, `tests`, and `docs` shows the three names only at their definitions and in generated tables.

## Reason for Change
The types suggest error and result contracts that session services do not implement.

## Implementation Intent
Delete only.

## Requirements
- `REQ-001`: Remove the three types without changing anything else.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/exceptions.py` | Delete `ConversationStateError` and `DbMaintenanceError`. | No user. | REQ-001; AC-1 | `scripts/agent/services/exceptions.py` `DbMaintenanceError` (checked in Step 3) | N/A: no behavior | Verified |
| `scripts/agent/services/models.py` | Delete `ExportResult` and the `ExportFormat` import. | No user. | REQ-001; AC-1 | `scripts/agent/services/models.py` `ExportResult` (checked in Step 3) | N/A: no behavior | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/enums.py` | `ExportFormat` stays. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no match for the two exception names in `scripts` and `tests`, or for `ExportResult` in `scripts/agent`.

## Tests
- (`REQ-001`) No new test; existing `tests/agent` suite.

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
| `scripts/agent/services/exceptions.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
N/A: deletion of unreferenced types.

## Implementation steps
1. **Phase 1: exceptions.py**
   - [ ] Delete `ConversationStateError` and `DbMaintenanceError`. (`REQ-001`; `scripts/agent/services/exceptions.py`)
2. **Phase 2: models.py**
   - [ ] Delete `ExportResult` and the `ExportFormat` import. (`REQ-001`; `scripts/agent/services/models.py`)

### Release units
N/A: no release unit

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
| 1 | exceptions.py | Completed | — | 20261225-174709 |  |
| 2 | models.py | Completed | — | 20261225-174709 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-173315_01_scripts_agent_services_exceptions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-173315_02_scripts_agent_services_models.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164430_svctypes001_remove-unused-service-types.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-173106
- **Evidence revision**: b0385375f1c0d7755ca5a858f568e05ffcfc1b7a
- **Related target files**: `scripts/agent/services/exceptions.py`, `scripts/agent/services/models.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/services/exceptions.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/services/models.py` | 2 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-173315 -->
