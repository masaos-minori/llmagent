## Goal
Narrow the private helper to the values it reads.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/rag/ingestion/document_manager.py`.

## Assumptions
N/A: none

## Design decisions
- Behaviour not named in the Plan stays unchanged.

## Alternatives considered
N/A: private helpers or test change only

## Implementation
### Target file
`scripts/rag/ingestion/document_manager.py`

### Procedure
1. Narrow `_is_file_unchanged` to the two ETag arguments and update its caller.

### Method
Direct edit.

### Details
N/A: the procedure steps are complete

## Compatibility considerations
N/A: private helpers or test change only

## Security considerations
N/A: private helpers or test change only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run ruff check`, `uv run mypy`, and `uv run pytest` for the module

## Completion criteria
- The procedure steps are applied and the checks pass.

## Out of Scope
- Any other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-002356 | 20261225-002356 | Checks passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-002356 | 20261225-002356 | Checks passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-002356 | 20261225-002356 | Checks passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-002356 | 20261225-002356 | Checks passed |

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
- **Source issue**: issues/20261224-235808_ragunused001_unused-freshness-comparison-arguments.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-235943_ragunused001_unused-freshness-comparison-arguments.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-000125
- **Related target files**: `scripts/rag/ingestion/document_manager.py`
