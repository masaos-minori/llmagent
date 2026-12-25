## Goal
Extract `_purge_stream`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- `run_purge` keeps the loop, results and events.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/audit_store/retention.py`
### Procedure
Extract `_purge_stream`.
### Method
Direct edit.
### Details
REQ-001: Extract the per-stream loop body into `_purge_stream`, which takes the remaining batch allowance and returns deleted and blocked counts.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Retention policy, legal holds, purge event content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-224827 | 20261225-224827 |  |
| 2 | Run the validation | Completed | 20261225-224827 | 20261225-224827 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-210916_purgesplit001_split-the-per-stream.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223855_purgesplit001_split-the-per-stream.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-224805
- **Related target files**: `scripts/audit_store/retention.py`
