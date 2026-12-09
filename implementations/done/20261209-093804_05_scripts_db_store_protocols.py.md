## Goal
Make `validate_embedding_blob` apply the shared BLOB rules so zero bytes, non-multiples of four, and unexpected lengths are named mismatches, with the dimension still defined only in this module.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 1 document. `db` -> `shared` is allowed.
- `validate_embedding_blob` stays length-only (`check_finite=False`): `scripts/db/session_consistency.py:156` calls it and then counts non-finite vectors separately (`non_finite_embedding_count`), so folding finiteness in would reclassify those rows as dimension mismatches. The finiteness scan of stored rows is row 7's.
- `QWEN3_EMBEDDING_DIMS`, `get_embedding_dims`, and `get_embedding_bytes` are unchanged (`scripts/db/store_protocols.py:22-31`).

## Design decisions
- Call `blob_violation` (new) with `check_finite=False`; map `NOT_BYTES` to the existing `TypeError(f"Embedding must be bytes, got {type}")`, and `LENGTH` to the existing `ValueError` text `Embedding BLOB must be {expected_bytes} bytes ({expected_dims} float32 dims), got {len}`, with the zero-byte and non-multiple-of-four cases using the same shape so existing pins hold.
- Pass `get_embedding_dims()` as the argument; do not import the constant into `shared/`.

## Alternatives considered
Adding the finiteness check here was rejected for the session counter reason above.

## Implementation
### Target file
`scripts/db/store_protocols.py`
### Procedure
- In `scripts/db/store_protocols.py`, import `blob_violation` (new) from `shared.vector_validation` (new).
- Rewrite the body of `validate_embedding_blob` (`:35-44`) around one `blob_violation` call and the mappings above.
### Method
- `store_impl.py:46` and `:54` (insert and search) keep calling the same function; the public signature is unchanged.
### Details
- Update the docstring to state the three length cases.

## Compatibility considerations
Same exceptions and the same message for a wrong length; zero-byte and partial blobs already failed the exact-length check, so behavior is unchanged and only the diagnostics are now explicit.

## Security considerations
Rejects malformed BLOBs before they reach `vec0`; no content in messages.

## Rollback considerations
Revert the commit; no persisted state.

## Validation plan
- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_embedding_dimension.py tests/db/test_session_consistency.py`
- `uv run ruff format scripts/db/store_protocols.py`; `uv run ruff check scripts/db/store_protocols.py`; `uv run mypy scripts/db/store_protocols.py`; `uv run lint-imports`

## Completion criteria
- Zero-byte, partial, and wrong-length blobs raise the pinned `ValueError`; the session consistency counters are unchanged; the dimension is defined once.

## Out of Scope
Per-row finiteness on the query path; any change to `QWEN3_EMBEDDING_DIMS`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Covered by the row 13 document (`tests/db/test_db_store_impl.py`). | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 4 | Documentation: Documented by the row 19 and 20 documents. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-004 (stored BLOB contract), REQ-008 (dimension stays here)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/db/store_protocols.py`
