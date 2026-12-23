## Goal
- Modify: add `QWEN3_EMBEDDING_DIMS`, `get_embedding_dims`, `get_embedding_bytes`, and `validate_embedding_blob`, export them, and rewrite the dimension paragraph of the docstring.

## Scope
**Release unit**: change
- One target file: `scripts/shared/vector_validation.py`, with its companion tests.

## Assumptions
- `blob_violation` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/shared/vector_validation.py`
### Procedure
- Modify: add `QWEN3_EMBEDDING_DIMS`, `get_embedding_dims`, `get_embedding_bytes`, and `validate_embedding_blob`, export them, and rewrite the dimension paragraph of the docstring.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The helpers are defined in `shared.vector_validation` and the old module is deleted with every import updated.

### Companion test files
- `tests/db/test_embedding_dimension.py`
  - Procedure: Modify: point the `db.store_protocols` references at `shared.vector_validation`.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg store_protocols scripts tests tools` returns nothing and `lint-imports` passes.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-024307 | 20261224-024307 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-024307 | 20261224-024307 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-024307 | 20261224-024307 |  |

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
- **Source issue**: issues/done/20261224-000125_db003_merge-store-protocols-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003113_db003_merge-store-protocols-module.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004432
- **Related target files**: `scripts/shared/vector_validation.py`, `tests/db/test_embedding_dimension.py`
