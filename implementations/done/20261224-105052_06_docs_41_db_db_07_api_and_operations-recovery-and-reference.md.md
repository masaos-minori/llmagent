## Goal
- Modify: replace the Python-only procedure with the command and the exclusive-access step.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`.

## Assumptions
- the `RAG data` bullet of section 9.7 (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
### Procedure
- Modify: replace the Python-only procedure with the command and the exclusive-access step.
### Method
- Direct edit of the file.
### Details
- `REQ-003`: The documents state the command and that `rag-pipeline-mcp` and ingestion must be stopped first.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- db_07 and agent_07_07 describe the command; db_07 no longer says no command reaches RAG recovery.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-105350 | 20261224-105350 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-105350 | 20261224-105350 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261224-095522_dbrec001_add-rag-recovery-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-104524_dbrec001_add-rag-recovery-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-105052
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
