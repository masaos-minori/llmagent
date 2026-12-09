## Goal
Consume only the active generation of each stem and make the per-group defense-in-depth check use the new key without deepening `ingest_url_group`'s complexity.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on the rows 1, 2, and 21. `ingest_url_group` is already radon D(21): the change must not raise it.
- The nine-field tuples at `scripts/rag/ingestion/ingester.py:282-292` and `:302-312` hold `chunk_type`; after the key change they must hold `generation_id` instead.
- This file is also a target of the ingest-exit-routing plan (different functions: that plan changes exit codes and routing results).

## Design decisions
- Replace both tuples by `ChunkGeneration.from_document(...)` comparisons (already imported at `:26`), which removes the duplicated field lists and lowers the branch count.
- Replace `sorted(self._chunk_dir.glob("*.json"))` (`:190`) with `select_active_chunk_files(self._chunk_dir)` (new, from row 1), sorted.

## Alternatives considered
Editing both tuples in place was rejected (keeps three copies of the field list).

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`
### Procedure
- In `ingest_all`, resolve the chunk files through the active-generation helper.
- In `ingest_url_group`, build `first_key` (new) and each `cf` through `ChunkGeneration.from_document`; the index check at `:329` is unchanged and now holds for one mixed text+code sequence.
### Method
- Log (not route) the generation-scoped files skipped because their generation is not active.
### Details
- Run `radon cc -s` before and after; `ingest_url_group` must not exceed D(21).

## Compatibility considerations
Hand-written chunk files without generation-scoped names are passed through as before and rejected by the strict reader if they lack the envelope.

## Security considerations
Stale generations are never ingested.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/ tests/integration/test_ingestion_e2e.py -m "not production_paths_allowed"`
- `uv run ruff format scripts/rag/ingestion/ingester.py`; `uv run ruff check scripts/rag/ingestion/ingester.py`; `uv run mypy scripts/rag/ingestion/ingester.py`; `uv run radon cc -s scripts/rag/ingestion/ingester.py`

## Completion criteria
- Only the active generation is ingested; a group mixing generations fails the group check; text and code chunks of one document ingest as one group; complexity is not worse.

## Out of Scope
Exit codes and routing recovery.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 12, 13, and 22 documents. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 16 document. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-002, REQ-003 (consume only the active generation; consistent group key)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/ingester.py`
