## Goal

Refuse RAG ingestion and rebuild at `critical` at the owning write path, while safe reads from a consistent index stay available (REQ-005, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/rag/ingestion/ingester.py`.

## Assumptions
- The level is read from the shared revalidation tracker for `rag.sqlite`; this module takes no measurement.
- Refusal reuses the failure shape this path already reports, so no new exception type is introduced.

## Design decisions
- Admission is a decision at this write path, not in a generic gate (ADR-008 DD-25 prohibits a generic capacity gate), and it covers both the incremental run and the rebuild path.
- A refused ingestion is reported as a failure result, so a caller cannot count a refused URL as ingested.
- Reads are not guarded: the index stays readable from a consistent state, which is what keeps the store recoverable without a write.

## Alternatives considered
- Guarding only `ingest_all` — rejected: the per-group entry point is also a write path and must refuse.
- Refusing reads as well — rejected: AC-4 keeps safe reads available.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`
### Procedure
- Add a guard at the write entry points (`ingest_all` and `ingest_url_group`) that consults the level for `rag.sqlite` and refuses the write when the level is critical.
- Report the refusal through the existing per-URL failure result shape.
### Method
- The guard reads the level from the tracker through the store-to-path map; the embedding and file-writing code is unchanged.
- A dry-run or read-only call must not be refused.
### Details
- The failure reason recorded on the result names the capacity refusal, so the outcome is distinguishable from an embedding failure.

### Companion test files
- `tests/rag/ingestion/test_rag_ingester.py`
  - Procedure: add an admission case that asserts ingestion and rebuild are refused at critical and that reads stay available.
  - Validation: `uv run pytest tests/rag/ingestion/test_rag_ingester.py` reports the new case passing.

## Compatibility considerations
- The module has 3 importers; the guard is additive and the public signatures stay the same.

## Security considerations
- No new boundary; the guard only declines a write.

## Rollback considerations
- Revert the commit; the guard has no consumer outside the tests.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_rag_ingester.py`
- `uv run ruff check`, `uv run mypy`

## Completion criteria
- A critical `rag.sqlite` refuses ingestion and rebuild and reports a failed result, while safe reads continue (AC-4).

## Out of Scope
- The vocabulary, the collector, the configuration resolution, and readiness reporting.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on Plan rows 1 and 18 |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_rag_ingester.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | — |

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
- **Requirement ID**: `REQ-005`, `AC-4`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`
