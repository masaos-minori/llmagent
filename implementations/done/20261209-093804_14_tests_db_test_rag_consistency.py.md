## Goal
Add the malformed-row-after-valid-row, count, bounded-sample, observed-dimension, and no-contents tests for the stored-vector checks.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- Depends on rows 6, 7, and 8. The existing all-row length tests at `tests/db/test_rag_consistency.py:1342-1385` already pin `_check_embedding_dimension`; they stay unchanged, so no existing pin needs rewriting (the Plan's single-row pin wording was stale, corrected 20261209).
- `_make_rag_db()` (used at `:1357`) builds a `chunks_vec` table; the new tests insert blobs built with `struct.pack`.

## Design decisions
- Cover three table states: a valid first row followed by a NaN-holding row; more than 10 bad rows (count is the total, sample length is 10); an empty table.

## Alternatives considered
N/A: extends an existing test module.

## Implementation
### Target file
`tests/db/test_rag_consistency.py`
### Procedure
- Add tests for `_check_stored_vector_elements` (new): `(1, (bad,))` for valid-then-NaN, `(15, ten ids)` for 15 bad rows, `(0, ())` for empty and for all-valid; a wrong-length row is not counted here.
- Add tests for `_observed_dimensions` (new): `(384,)`-style value for a short blob and `None` for a NULL embedding.
- Add `check_rag_consistency` tests: the report has `invalid_vector_element_count == 1`, `affected_invalid_vector_chunk_ids == (bad,)`, `overall_state == "inconsistent"`, and the rendered issue text contains the count and ids but no float literal from the vector.
- Add a fail-closed test: a `sqlite3.Error` from the element scan sets `embedding_unverified` and never a zero count.
### Method
- Reuse the existing `_report(...)` and db helpers in the file.
### Details
- Assert absence of vector contents by checking the issue text against `repr` of the injected values.

## Compatibility considerations
N/A: additive tests.

## Security considerations
Pins REQ-007: no vector contents in diagnostics.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_rag_consistency.py`
- `uv run ruff format tests/db/test_rag_consistency.py`; `uv run ruff check tests/db/test_rag_consistency.py`

## Completion criteria
- All new tests pass; the existing `:1342-1385` pins pass unchanged.

## Out of Scope
Recovery wording (row 15).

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
- **Requirement ID**: REQ-005, REQ-006, REQ-007 (all-row detection, count, bounded sample, no contents)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/db/test_rag_consistency.py`
