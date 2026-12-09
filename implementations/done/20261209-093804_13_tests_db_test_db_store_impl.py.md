## Goal
Add the zero-byte, non-multiple-of-four, and unexpected-length BLOB rejection tests that run the real `validate_embedding_blob`.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- Depends on the row 5 document. The existing tests at `tests/db/test_db_store_impl.py:361-403` patch `db.store_impl.validate_embedding_blob`; the new tests must not patch it.
- `tests/db/test_db_store_impl.py` is also a target of the contract-drift plan (overlap judged compatible: different tests).

## Design decisions
- Test `validate_embedding_blob` directly and through `SQLiteVectorStore.vec_insert` and `vec_search` so the store-level rejection is pinned.

## Alternatives considered
N/A: lightweight row.

## Implementation
### Target file
`tests/db/test_db_store_impl.py`
### Procedure
- Add tests: `b""` raises `ValueError` mentioning the expected bytes and `got 0`; a blob of `get_embedding_bytes() - 1` bytes (non-multiple of four) and one of `384 * 4` bytes raise `ValueError`; a `str` raises `TypeError`; a correct-length blob passes.
### Method
- Use `MagicMock` db for the store-level cases and assert `execute` is not called on rejection.
### Details
- Keep the patched-validator tests unchanged.

## Compatibility considerations
N/A: additive tests.

## Security considerations
N/A: tests.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_embedding_dimension.py`
- `uv run ruff format tests/db/test_db_store_impl.py`; `uv run ruff check tests/db/test_db_store_impl.py`

## Completion criteria
- Each rejection class has a passing test that exercises the real validator.

## Out of Scope
Finiteness (row 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update the tests described in Implementation > Procedure | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |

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
- **Requirement ID**: REQ-004 (stored BLOB rejection classes)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/db/test_db_store_impl.py`
