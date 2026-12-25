## Goal
No user (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- No other writer changes this file during the cycle.

- The Plan evidence still matches the source.

## Design decisions
- Delete or move only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/services/exceptions.py`
### Procedure
Delete `ConversationStateError` and `DbMaintenanceError`.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run pytest tests/agent`.

## Completion criteria
The change in Procedure is in place and validation passes.

## Out of Scope
`scripts/audit_store` `ExportResult`; `ExportFormat`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-174709 | 20261225-174709 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-174709 | 20261225-174709 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261225-164430_svctypes001_remove-unused-service-types.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-173106_svctypes001_remove-unused-service-types.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-173315
- **Related target files**: `scripts/agent/services/exceptions.py`
