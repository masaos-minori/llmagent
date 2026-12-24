## Goal
- Refuse a corrupt generation file or a malformed manifest with `RestoreError`.

## Priority
High

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The swap, verify and rollback sequence.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
Observed: `validate_candidate` raises `sqlite3.DatabaseError` for a generation file that is not a database. It also converts manifest `generation` and `user_version` with `int()`, which raises `ValueError` or `TypeError`. `maintenance_cli.main` catches `RestoreError` but none of these, so the operator gets a traceback instead of a refusal.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Refuse every unreadable candidate before the swap begins.

## Requirements
- `REQ-001`: A candidate that is not a database raises `RestoreError`.
- `REQ-002`: A non-integer identity or manifest number raises `RestoreError`, with no filesystem change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_restore.py` | Modify: split `validate_candidate` and convert database and number errors. | The behaviour or structure is here. | REQ-001, REQ-002 | `validate_candidate` calls `int()` and `conn.execute` unguarded in `scripts/audit_store/maintenance_restore.py` (checked in Step 3) | `tests/audit_store/test_maintenance_restore.py` | Verified |
| `tests/audit_store/test_maintenance_restore.py` | Modify: add one case per corrupt input. | It pins the change. | REQ-001, REQ-002 | existing restore refusal tests in `tests/audit_store/test_maintenance_restore.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A candidate that is not a database raises `RestoreError`.
- `AC-2` (`REQ-002`): A non-integer identity or manifest number raises `RestoreError`, with no filesystem change.

## Tests
Unit tests per corrupt input; ruff, mypy, pytest. (REQ-001, REQ-002)

## Documentation Impact
Regenerate references and manifests with `tools/generate_reference_table.py` when a documented symbol changes; otherwise no document change.

## Assumptions
- N/A: none

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | none | none | none | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_restore.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/audit_store/test_maintenance_restore.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
Three helpers: load manifest, read identity, compare. Existing messages stay.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/audit_store/maintenance_restore.py` (REQ-001)
   - [ ] Edit `tests/audit_store/test_maintenance_restore.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/maintenance_restore.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

## Risks
- **Risk**: a refactor changes check order or a message → **Mitigation**: existing tests stay unchanged and pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change | In Progress | — | — |  |
| 2 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-000119_01_scripts_audit_store_maintenance_restore.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000119_02_tests_audit_store_test_maintenance_restore.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235802_auditfix001_restore-corrupt-candidate-refusal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235937
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/audit_store/maintenance_restore.py`, `tests/audit_store/test_maintenance_restore.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/audit_store/maintenance_restore.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_restore.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/audit_store/maintenance_restore.py` | 1 | AC-2 | `tests/audit_store/test_maintenance_restore.py` | Planned |
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `tests/audit_store/test_maintenance_restore.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_restore.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/audit_store/test_maintenance_restore.py` | 1 | AC-2 | `tests/audit_store/test_maintenance_restore.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000119 -->
