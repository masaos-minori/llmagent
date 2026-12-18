## Goal

Update the `get_or_create` call in `scripts/rag/ingestion/ingester.py` to the narrowed signature: no `db` argument and no `fetched_at` keyword (REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 after the ingestrev001 batch `20261218-101924` landed: the file is no longer unchanged from the evidence revision (the ChunkReadCache wiring shifted lines); file is 27493 B (gate 32768 B). Live anchors: the call `doc_store.get_or_create(...)` at `:407-417` passes `db` as the first positional argument (`:408`) and `fetched_at=first_data.fetched_at` as the last keyword (`:416`); `DocumentStore(db, doc_manager)` at `:279` stays as is.
- Landing order: same commit group as seq 03 (`get_or_create` loses `db` and `fetched_at`) — plan Phase 3.
- Cross-batch overlap: the ingestrev001 procedures (batch `20261218-101924`) edit `__init__` (cache creation), `ingest_all` and the `_read_chunk_json` alias; this row edits only the `:386-395` argument list inside `ingest_url_group` — different statements, any order (recorded in both plans).

## Design decisions
- Only the argument list changes; `first_data.fetched_at` remains used by the freshness values the pipeline carries elsewhere (the parameter is dead only for `get_or_create`), so no other use of `fetched_at` in `ingest_url_group` is touched.

## Alternatives considered
- None beyond the plan's Decision: the call must match the producer's narrowed signature in the same commit boundary.

## Implementation
### Target file
`scripts/rag/ingestion/ingester.py`

### Procedure
- In the `doc_store.get_or_create(...)` call (`:407`): remove the `db,` positional argument (`:408`) and the `fetched_at=first_data.fetched_at,` keyword (`:416`); the remaining arguments (`url`, `title`, `lang`, `force`, `etag=`, `last_modified=`, `chunking_strategy=`) keep their order.

### Method
- Plan Phase 3; covered by `tests/rag/ingestion/test_rag_ingester.py` and `tests/rag/ingestion/test_ingester.py` (mocks accept the narrower signature; re-verified: neither file contains a real `get_or_create` call site).

### Details
- After the change `rg -n "fetched_at=" scripts/rag/ingestion/ingester.py` shows no `get_or_create` keyword; `first_data.fetched_at` may still appear elsewhere in the pipeline (allowed).

## Compatibility considerations
- `test_rag_ingester.py` mocks `DocumentManager`/`DocumentStore` (11 constructions re-verified): MagicMock calls accept any arguments, so mock-based tests stay green through the signature change; the real-signature check is mypy.

## Security considerations
N/A: argument removal.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | pipeline tests | `uv run pytest tests/rag/ingestion/test_rag_ingester.py tests/rag/ingestion/test_ingester.py -q` | Green (AC-4, AC-5) |
| Types | Static | `uv run mypy scripts` | Green at the narrowed call |

## Completion criteria
- The `get_or_create` call passes neither `db` nor `fetched_at` and the pipeline suites are green (AC-4, AC-5).

## Out of Scope
- The chunk-read cache wiring (ingestrev001 procedures); `get_or_create`'s `title`/`chunking_strategy` dead parameters (ingestrev007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-151212 | 20261218-151212 | 20261218: landed in Phase 2/3 boundary; freshness + directory suites green |
| 2 | N/A: covered by existing pipeline tests | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-152215 | 20261218-152215 | 20261218 batch-end validation: directory 580 green; full suite 20057 passed 1 skipped; diff-cover 100% (40 lines); mypy 719 files; lint-imports 10 kept; validation gates pass |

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
- **Requirement ID**: `REQ-004` (no `fetched_at` argument); `REQ-005` (no `db` argument)
- **Source issue**: issues/20261214-215047_ingestrev003_freshness-query-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175723_ingestrev003_freshness-query-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-104852
- **Related target files**: `scripts/rag/ingestion/ingester.py`
