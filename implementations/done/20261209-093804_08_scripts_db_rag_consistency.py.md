## Goal
Run the element scan inside `check_rag_consistency`, record its count and samples on the report, and add a finding so a database with invalid stored vectors is inconsistent.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- Depends on rows 6 and 7. The existing fail-closed rule is kept: a `sqlite3.Error` in the embedding probe sets `embedding_unverified` and never reads as a healthy zero (`scripts/db/rag_consistency.py:97-117`).
- `_CHECKS` order is the repair-guidance and recovery-summary order; the new rule is appended after the ragrem003 entries (`:559-562`) so the existing order is preserved.

## Design decisions
- Run `_check_stored_vector_elements` and `_observed_dimensions` in the same `try` as `_check_embedding_dimension`, so one failure marks the dimension unverified and the diagnostic text names the probe.
- New `_invalid_vector_elements_issue` (new) with `[CRITICAL]` severity, message `Stored embedding vectors contain non-finite elements (rows={n}, expected_dims={d}, chunk_ids={sample})`; extend `_embedding_dimension_issue` (`:387-395`) with `observed={...}` from `affected_dimension_observed`.

## Alternatives considered
A separate unverified flag for the element scan was rejected: one embedding probe, one fail-closed flag.

## Implementation
### Target file
`scripts/db/rag_consistency.py`
### Procedure
- In `scripts/db/rag_consistency.py`, import the two new probes and call them after `_check_embedding_dimension` (`:111-114`); store the results in new locals and pass them to the `RagConsistencyReport(...)` call (`:147-154`).
- Add `_invalid_vector_elements_issue` (new) and append `_ConsistencyCheck(lambda report: report.invalid_vector_element_count == 0, _invalid_vector_elements_issue)` to `_CHECKS`.
- Update `_embedding_dimension_issue` to include the observed dimensions, formatted with the existing `_ids_sample` style (ids and integers only).
### Method
- `is_consistent` and `summarize_issues` derive from `_CHECKS`, so no other aggregation code changes.
### Details
- `fatal_count` and `findings` follow the existing `ConsistencyFinding` construction used by the sibling issue builders.

## Compatibility considerations
A report built without the new fields stays consistent; `overall_state` derivation reads `_CHECKS`, so invalid vectors yield `inconsistent`.

## Security considerations
Messages carry counts, ids, and dimensions only.

## Rollback considerations
Revert the commit; read-only probes.

## Validation plan
- `uv run pytest tests/db/test_rag_consistency.py tests/db/test_db_recovery.py tests/db/test_recovery_drill.py`
- `uv run ruff format scripts/db/rag_consistency.py`; `uv run ruff check scripts/db/rag_consistency.py`; `uv run mypy scripts/db/rag_consistency.py`; `uv run radon cc -s scripts/db/rag_consistency.py`

## Completion criteria
- A table with a valid first row and a non-finite second row reports `inconsistent` with the count and sample; the unverified rule still wins on a probe error; messages hold no vector content.

## Out of Scope
Changing `overall_state` semantics or the startup policy point.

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
- **Requirement ID**: REQ-005, REQ-006 (invalid vectors make the database not healthy), REQ-007
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/db/rag_consistency.py`
