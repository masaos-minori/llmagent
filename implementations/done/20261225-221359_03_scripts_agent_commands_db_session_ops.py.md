## Goal
Modify `DbSessionOps.__init__`.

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
`scripts/agent/commands/db_session_ops.py`
### Procedure
Modify `DbSessionOps.__init__`.
### Method
Direct edit.
### Details
REQ-002: Delete the fields and the argument. `/session stats` builds its output from `sessions` and `messages` only, and its route returns `None`.

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: update the cases for REQ-002.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`
- `tests/agent/commands/test_command_blocking_offload.py`
  - Procedure: update the cases for REQ-002.
  - Validation: `uv run pytest tests/agent/commands/test_command_blocking_offload.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_db_maintenance_service.py tests/agent/commands -q`

## Completion criteria
- REQ-002 holds and the validation passes.

## Out of Scope
- `DbHealth.wal_pages` (printed by `/session health` through `_report_job`; rejected), RAG statistics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222309 | 20261225-222309 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222309 | 20261225-222309 | implemented and validated |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-210328_dbfields001_remove-constant-db-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221309_dbfields001_remove-constant-db-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221359
- **Related target files**: `scripts/agent/commands/db_session_ops.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`
