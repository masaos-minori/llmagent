## Goal
Modify `resolve_store` and the `identity_mismatch` message.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small single-module change.

## Implementation
### Target file
`scripts/shared/mcp_dedup.py`
### Procedure
Take `config`; probe and recreate with `open_dedup_store(config)`; re-raise `identity_mismatch`; reword its message.
### Method
Direct edit.
### Details
REQ-001, REQ-002: New store is stamped with default values.

### Companion test files
- `tests/shared/test_mcp_dedup_identity.py`
  - Procedure: add or update cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/shared/test_mcp_dedup_identity.py -q`
- `tests/shared/test_execution_snapshot.py`
  - Procedure: add or update cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/shared/test_execution_snapshot.py -q`

## Compatibility considerations
N/A: small single-module change.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/mcp_servers tests/integration/test_call_state_matrix_across_processes.py -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- Other files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-220045 | 20261225-220045 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-220045 | 20261225-220045 | implemented and validated |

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
- **Source issue**: issues/20261225-211413_dedupres001_resolve-dedup-with-config.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215633_dedupres001_resolve-dedup-with-config.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-215640
- **Related target files**: `scripts/shared/mcp_dedup.py`, `tests/shared/test_mcp_dedup_identity.py`, `tests/shared/test_execution_snapshot.py`
