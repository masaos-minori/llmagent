# Implementation: scripts/audit_store/maintenance_protocol.py

Source plan: `plans/20261226-013536_auditpartial001_report-a-partly-run.md`

## Goal
`REQ-001`: define the partial-effect error.

## Scope
**In:**
- Define the partial-effect error.

**Out:**
- Making a multi-stream purge atomic and the deletion rules.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- The reply code set is closed, so `append_unknown` is reused.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/audit_store/maintenance_protocol.py`

### Procedure
1. Define the partial-effect error.

### Method
Edit in place.

### Details
Follow the Requirement text.

### Companion test files
- `tests/audit_store/test_maintenance_partial_effect.py` (new)
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/audit_store -q -n logical`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/audit_store -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001` hold.

## Out of Scope
- Making a multi-stream purge atomic and the deletion rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the change | Completed |  |  |  |
| 2 | Add or update tests | Completed |  |  |  |
| 3 | Validate | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261226-010724_auditpartial001_report-a-partly-run.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-013536_auditpartial001_report-a-partly-run.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-013543
- **Related target files**: `scripts/audit_store/maintenance_protocol.py`, `tests/audit_store/test_maintenance_partial_effect.py`
