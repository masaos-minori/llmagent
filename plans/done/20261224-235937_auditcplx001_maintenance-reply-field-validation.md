## Goal
- Validate reply fields through a per-field table and reject `bool` where a count is required.

## Priority
Medium

## Scope
- **In-Scope**: the changes listed in Requirements.
- **Out-of-Scope**: The wire format and reply field names.
- **Dependencies**: N/A: none

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`maintenance_reply` checks a count with `isinstance(value, int)`, which accepts `True`. The function has complexity 19 (`ruff check --select C901`) from one branch per field.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Dispatch reply field validation by field name.

## Requirements
- `REQ-001`: Each reply field is validated by one rule taken from a table.
- `REQ-002`: A `bool` is refused where a count is required.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Modify: replace the branch chain in `maintenance_reply`. | The behaviour or structure is here. | REQ-001, REQ-002 | `maintenance_reply` accepts `isinstance(value, int)` in `scripts/audit_store/maintenance_protocol.py` (checked in Step 3) | `tests/audit_store/test_maintenance_protocol.py` | Verified |
| `tests/audit_store/test_maintenance_protocol.py` | Modify: add the bool refusal case. | It pins the change. | REQ-002 | existing reply contract tests in `tests/audit_store/test_maintenance_protocol.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each reply field is validated by one rule taken from a table.
- `AC-2` (`REQ-002`): A `bool` is refused where a count is required.

## Tests
Unit tests; ruff, mypy, pytest. (REQ-001, REQ-002)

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
| `scripts/audit_store/maintenance_protocol.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |
| `tests/audit_store/test_maintenance_protocol.py` | Modify | module callers | N/A: not measured | 1 | None: existing file |

## Design
A mapping from field name to validator, with the count rule as the default.

## Implementation steps
1. **Phase 1: Change**
   - [ ] Edit `scripts/audit_store/maintenance_protocol.py` (REQ-001)
   - [ ] Edit `tests/audit_store/test_maintenance_protocol.py` (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run ruff, mypy and pytest for the changed files (REQ-002)
   - [ ] Confirm that `deploy.sh` needs no change because no file is added (REQ-002)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/maintenance_protocol.py` | Unit | `uv run pytest tests -n logical` | pass | Full run passed at the previous commit cycle |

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
| implementations/20261225-000100_01_scripts_audit_store_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-000100_02_tests_audit_store_test_maintenance_protocol.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-235803_auditcplx001_maintenance-reply-field-validation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-235938
- **Evidence revision**: 8e011815ee7fb8be303ce811011db2b0b498efd3
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_protocol.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria of the source Issue | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-1 | `tests/audit_store/test_maintenance_protocol.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `scripts/audit_store/maintenance_protocol.py` | 1 | AC-2 | `tests/audit_store/test_maintenance_protocol.py` | Planned |
| REQ-002 | Required Changes and Acceptance Criteria of the source Issue | `tests/audit_store/test_maintenance_protocol.py` | 1 | AC-2 | `tests/audit_store/test_maintenance_protocol.py` | Planned |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-000100 -->
