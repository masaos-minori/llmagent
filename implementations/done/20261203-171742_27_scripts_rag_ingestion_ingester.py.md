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
- Correction on the rebuild half of the row: no rebuild entry point exists in this module, and none exists anywhere in `scripts/rag` (`grep -i rebuild scripts/rag` returns nothing). The re-ingestion path is `force=True` on `ingest_all` and `ingest_url_group`, which deletes existing document records before re-inserting; the guard covers it because the refusal happens before any statement runs. If an FTS or index rebuild owner exists outside this Plan's target table, it is a follow-up issue, not this row.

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
- Correction on that sentence: `IngestionFailureReason` (`scripts/rag/exceptions.py:51-59`) has no capacity member, and that file is not a Plan target, so no member is added here. The refused group records the existing `STORAGE_FAILED`, and the capacity refusal itself is named in the warning log, which is this path's existing reporting; `main()` does not inspect the return value, so the log is the reporting for the batch path.
- Correction on the reporting shape per entry point: the per-URL shape is `IngestUrlResult`, so `ingest_url_group` reports the refusal as a failure result with `n_failed` equal to the group's files. `ingest_all` has no result object to carry a reason, so it reports the refusal as the outcome it already has for a run that did nothing: `None` plus a warning. Both shapes keep a caller from counting a refused URL as ingested.
- Correction on the dry-run clause: no dry-run or read-only call exists in this module (`grep -i dry_run scripts/rag` returns nothing), so the clause states nothing this module can satisfy. What is asserted instead is that the guard sits only at the two write entry points, so a read that does not write — `DocumentManager.check_consistency()` — is not refused at critical (AC-4).
- The tracker is read through a keyword-only `capacity` parameter that defaults to `None`; no Plan row wires it, so the guard admits every write unless the caller supplies the tracker the collector feeds. `RAG_STORE_KEY = "rag"` matches the `rag` key of `db.config.CAPACITY_STORE_PATH_KEYS`; no path lookup is needed at the write path.

### Companion test files
- `tests/rag/ingestion/test_rag_ingester.py`
  - Procedure: add an admission case that asserts ingestion and rebuild are refused at critical and that reads stay available.
  - Validation: `uv run pytest tests/rag/ingestion/test_rag_ingester.py` reports the new case passing.

## Compatibility considerations
- Correction on the importer count: production fan-in is 0 (`tools/scan_import_graph.py rag.ingestion.ingester`); the module is reached through its own `main()` entry point, and 5 test modules import it. The claimed 3 importers is not what the graph shows.
- Correction on the signatures: the guard adds a keyword-only `capacity` parameter, so the public signatures do change. Existing callers keep working because the parameter defaults to `None`; the change is additive and no existing field or default is touched.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | Guard added at the two write entry points through a keyword-only capacity parameter (default None), store key RAG_STORE_KEY = rag. ingest_url_group reports the refusal as the per-URL failure result it already returns, with the existing STORAGE_FAILED reason because IngestionFailureReason has no capacity member and scripts/rag/exceptions.py is not a target; ingest_all reports it as None plus a warning. Deviation: no rebuild entry point exists in this module or in scripts/rag, so force=True re-ingestion is the covered path. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_rag_ingester.py`) | Completed | 2026-12-03 | 2026-12-03 | TestCapacityAdmissionAtTheRagWritePath added (5 cases): group refused at critical with no statement run and no routing, whole batch refused before the connection opens, warning level not refused, no tracker refuses nothing, and a read is not refused (the read path takes no tracker). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | tests/rag/ingestion/ reports 403 passed (test_rag_ingester.py 16, of which 5 new); ruff, mypy and the validation gates pass; module 22311 B of 32768; generate_reference_table --check reports no drift. Importer count corrected to production fan-in 0. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-03 | 2026-12-03 | documentation is out of scope for this row; no docs/ row in the Plan target table maps to scripts/rag/ingestion/ingester.py. |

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
