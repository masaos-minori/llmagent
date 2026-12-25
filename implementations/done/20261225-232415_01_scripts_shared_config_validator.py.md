## Goal
Merge the checks and report every bad template.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- The table is a module constant next to the other key tables.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/shared/config_validator.py`
### Procedure
Merge the checks and report every bad template.
### Method
Direct edit.
### Details
REQ-001: `_extract_rag_section` is gone and one table drives the removed-key check with unchanged messages and order.
REQ-002: Each non-string prompt template produces its own error.

## Compatibility considerations
A config with two bad templates now lists two errors; it was refused before as well.

## Security considerations
The same keys are rejected.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/rag -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Numeric ranges and capacity checks.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-232524 | 20261225-232524 |  |
| 2 | Run the validation | Completed | 20261225-232524 | 20261225-232524 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-211414_ragval001_tidy-rag-config-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-232408_ragval001_tidy-rag-config-validator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-232415
- **Related target files**: `scripts/shared/config_validator.py`
