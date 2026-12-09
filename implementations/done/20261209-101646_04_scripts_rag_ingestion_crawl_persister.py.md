## Goal
Write the full envelope, including a generation id, in both crawl writers (`save` and `save_http`).

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Depends on the row 1 constants and `compute_crawl_generation_id` (new).
- There are two writers (`scripts/rag/ingestion/crawl_persister.py:73-84` and `:131-141`); the Plan row names the file, so both are covered here.

## Design decisions
- Spread one envelope dict into both payloads: `schema_version` `"1"`, `artifact_type` `crawl`, `created_by` `crawler`, `generation_id` from `compute_crawl_generation_id`.
- `CrawlJsonPayload` (row 1) gains the four keys so the typed dicts stay valid.

## Alternatives considered
N/A: lightweight row.

## Implementation
### Target file
`scripts/rag/ingestion/crawl_persister.py`
### Procedure
- Add the envelope to the payload in `save` and `save_http`, importing the constants and the id function from `rag.ingestion.pipeline_utils` (the file already imports `CrawlJsonPayload` lazily, keep that style).
### Method
- `document_persistence.py` reads named fields only, so added keys do not affect it.
### Details
- `etag` stays the content SHA-256 used by freshness detection.

## Compatibility considerations
Existing crawl JSON in `rag-src/` would be rejected by the strict reader; none exists in production.

## Security considerations
N/A: no new input.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawl_persister_lang.py tests/rag/ingestion/test_ingestion_freshness.py`
- `uv run ruff format scripts/rag/ingestion/crawl_persister.py`; `uv run ruff check scripts/rag/ingestion/crawl_persister.py`; `uv run mypy scripts/rag/ingestion/crawl_persister.py`

## Completion criteria
- Both writers emit a payload that `read_crawl_json` accepts.

## Out of Scope
Crawler fetching logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 11 document. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 15 and 17 documents. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-001 (crawl artifacts carry the full envelope)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/crawl_persister.py`
