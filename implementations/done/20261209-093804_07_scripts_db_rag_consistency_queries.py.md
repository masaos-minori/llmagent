## Goal
Keep the all-row SQL length probe and add the Python-side scan of stored vectors for non-finite elements, plus the observed dimensions for the length-mismatch sample.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- `_check_embedding_dimension` (`scripts/db/rag_consistency_queries.py:253-270`) already counts every row with a window count and samples 10 ids; the Plan's single-row `LIMIT 1` text was stale (corrected 20261209). Its return shape `(count, ids)` is pinned at `tests/db/test_rag_consistency.py:1352-1368` and is not changed.
- SQL cannot decide finiteness of a float32 BLOB, so the scan runs in Python over the stored rows; only the report is bounded (count plus 10 ids), the scan itself reads every row, iterated by cursor in batches so the table is not materialized. Reading one `chunks_vec` BLOB is 4 KiB, so a 100k-row table is a few hundred MB of transient reads, not held in memory.
- Depends on rows 1 and 6.

## Design decisions
- New `_check_stored_vector_elements` (new): `(db, expected_dims) -> tuple[int, tuple[int, ...]]`, using `blob_violation` (new) and counting only `NON_FINITE` violations; length faults and NULL embeddings are already counted by the SQL probe, so no row is double counted.
- New `_observed_dimensions` (new): `(db, chunk_ids) -> tuple[int | None, ...]` via `SELECT chunk_id, length(embedding) FROM chunks_vec WHERE chunk_id IN (...)`, divided by 4, `None` for NULL; only the sample ids are queried.

## Alternatives considered
Pure SQL was rejected (cannot test float finiteness). An unbounded Python list of every bad id was rejected by the bounded-sample requirement.

## Implementation
### Target file
`scripts/db/rag_consistency_queries.py`
### Procedure
- Add the two functions after `_check_embedding_dimension`; both let `sqlite3.Error` propagate like their sibling probes so `check_rag_consistency` can mark the dimension unverified.
- Iterate `db.execute("SELECT chunk_id, embedding FROM chunks_vec ORDER BY chunk_id")` with `fetchmany(256)`; keep a counter and the first 10 offending ids; never keep blobs.
- Update the module docstring list of probes (`:11-13`) to name the two new functions.
### Method
- An empty `chunks_vec` returns `(0, ())`, like the length probe.
### Details
- Pass `get_embedding_dims()` from the caller; this module already imports it (`:22`).

## Compatibility considerations
Additive; the existing probe and its pins are untouched.

## Security considerations
Read-only SQL; blobs are inspected transiently and never logged or returned.

## Rollback considerations
Revert the commit; read-only probes, nothing persisted.

## Validation plan
- `uv run pytest tests/db/test_rag_consistency.py`
- `uv run ruff format scripts/db/rag_consistency_queries.py`; `uv run ruff check scripts/db/rag_consistency_queries.py`; `uv run mypy scripts/db/rag_consistency_queries.py`; `uv run radon cc -s scripts/db/rag_consistency_queries.py`; `uv run bandit scripts/db/rag_consistency_queries.py`

## Completion criteria
- A valid first row followed by a row holding NaN is counted and its id sampled; a clean table returns `(0, ())`; no vector content leaves the function.

## Out of Scope
A per-row scan on the query path; changing the SQL length probe.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Covered by the row 14 document. | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 4 | Documentation: Documented by the row 21 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-004, REQ-005 (all stored rows), REQ-007 (bounded sample, no contents)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/db/rag_consistency_queries.py`
