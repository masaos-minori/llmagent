## Goal
Modify the `Logger(...)` path argument.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/agent/services/workflow_schema.py`
### Procedure
Modify the `Logger(...)` path argument.
### Method
Direct edit.
### Details
REQ-001: Substitute the existing constant from `shared.logger`; its value equals the literal.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -n logical -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- `scripts/rag` literals, other log files, the `shared/logger.py` docstring example.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-221859 | 20261225-221859 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-221859 | 20261225-221859 | implemented and validated |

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
- **Source issue**: issues/20261225-210329_agentlog001_use-agent-log-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221249_agentlog001_use-agent-log-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221339
- **Related target files**: `scripts/agent/services/workflow_schema.py`
