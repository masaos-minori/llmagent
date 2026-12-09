## Goal
Make `pipeline_utils.py` the one validation seam: strict envelope validation for both artifact types, deterministic generation ids, the manifest and pointer helpers, and active-generation resolution.

## Scope
**Release unit**: grouping key and continuity with the activation seam

## Assumptions
- Execution order: row 21 (`scripts/rag/models_data.py`) was appended to the Frozen Plan as a fallout row, so its `seq` is later than the rows that read the field it adds; implement it before rows 1 and 2 (the owner decides the order; the release unit allows the earlier members to be red until it lands).
- Layout (Plan assumptions, corrected 20261209): per source document, chunk files are `chunk/{stem}-{generation_id}-{idx:04d}.json`, the manifest is `chunk/{stem}-{generation_id}.manifest` (JSON content), and the pointer is `chunk/{stem}.active` holding the generation id; the manifest and pointer have no `.json` suffix so the `chunk/*.json` glob never sees them.
- Envelope: `schema_version` is the string `"1"` and any other value is rejected (unknown future versions included); `artifact_type` is `crawl` or `chunk` and a cross-type read is rejected; `created_by` is `crawler` for crawl artifacts and `chunk_splitter` for chunk artifacts; `generation_id` (new) matches `^[0-9a-f]{16}$`. Today `read_crawl_json` has no extra-key rejection (`scripts/rag/ingestion/pipeline_utils.py:96-135`), so envelope keys are required there, not merely tolerated.
- `ChunkFormatError` is the only exception raised (`scripts/rag/exceptions.py` is reference-only); no new class.
- No legacy artifacts exist in production, so a payload without the envelope is rejected with a clear message and no migration reader is written.

## Design decisions
- New `validate_envelope` (new): `(data, expected_type, label) -> str` returns the generation id after checking presence, string type, allowed values, version, and artifact type; both readers call it first.
- New `compute_chunk_generation_id` (new): first 16 hex of SHA-256 over the grouping-key fields in fixed order (url, title, lang, fetched_at, etag, last_modified, source_file, chunking_strategy) followed by the ordered chunk content digests; new `compute_crawl_generation_id` (new): over url, content, and code blocks. Deterministic, so a rebuild of identical content gives the same id.
- Manifest helpers: `build_manifest` (new), `validate_generation` (new) (new: manifest readable, id matches, `expected_count` (new) equals the listed and present files, every sha256 matches, every file passes `read_chunk_json`, payload `generation_id` (new) equals the manifest id, `chunk_index` values are exactly `0..n-1`), `write_pointer` (new) (new: tmp then `os.replace`), `read_pointer` (new), `cleanup_generation` (new), and `select_active_chunk_files` (new).

## Alternatives considered
One directory-wide pointer was rejected: `chunk/` holds many source documents. Timestamp ids were rejected (not reproducible). A migration reader was rejected (no legacy data).

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`
### Procedure
- Add the envelope constants and `validate_envelope` (new); call it from `read_crawl_json` and `read_chunk_json` before the key-set checks, make `schema_version`, `artifact_type`, `created_by`, and `generation_id` (new) required keys, and keep the existing missing/unknown key messages for the other keys.
- Return `generation_id` (new) on the chunk DTO: `read_chunk_json` passes it to `ChunkDocument(...)` (field added by the row 21 document); `read_crawl_json` validates it and does not return it.
- Extend `CrawlJsonPayload` and `ChunkJsonRaw` with the four envelope keys.
- Add the id functions, the manifest and pointer helpers, `cleanup_generation` (new), and `select_active_chunk_files` (new): for each stem with a `{stem}.active` pointer keep only `{stem}-{active_id}-*.json`; files whose name does not match the generation-scoped pattern are passed through unchanged so the strict reader rejects them as it does today; a generation-scoped file whose id differs from its pointer is skipped.
### Method
- All helpers take `chunk_dir` and `stem` explicitly and do no logging beyond the module logger; atomicity relies on `os.replace` within one directory.
- Hashes are SHA-256 over the file bytes; the manifest lists names relative to `chunk_dir`.
### Details
- Keep the module under the 32768-byte gate (`tools/check_module_size.py`); the file is about 9 KB today.
- `select_active_chunk_files` (new) must tolerate a missing `chunk_dir`, an empty directory, a pointer to a missing generation (treated as no active files for that stem), and a corrupt pointer (ignored with a warning).

## Compatibility considerations
Strict by design: pre-envelope payloads are rejected. Every in-repo writer (`crawl_persister.py`, `chunk_splitter.py`) and test fixture that feeds the readers is a target row of this Plan.

## Security considerations
Hash and name checks reject tampered or partial generations before activation; no path is taken from payload content (names derive from the stem and the validated id).

## Rollback considerations
Revert the commit; no schema or persisted state outside `rag-src/` changes.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py tests/rag/ingestion/test_chunk_grouping.py tests/rag/ingestion/test_generation_lifecycle.py`
- `uv run ruff format scripts/rag/ingestion/pipeline_utils.py`; `uv run ruff check scripts/rag/ingestion/pipeline_utils.py`; `uv run mypy scripts/rag/ingestion/pipeline_utils.py`; `uv run bandit scripts/rag/ingestion/pipeline_utils.py`; `uv run radon cc -s scripts/rag/ingestion/pipeline_utils.py`; `uv run python tools/check_module_size.py`

## Completion criteria
- Both readers reject missing, wrongly typed, or unknown envelope values and a cross-type read; every accepted payload yields a generation id; `validate_generation` (new) rejects a missing file, a hash mismatch, a count mismatch, and non-contiguous indices; `select_active_chunk_files` (new) returns only the active generation.

## Out of Scope
Exit codes and routing recovery (sibling plan), DB schema, migration reader, embedding validation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-104337 | 20261209-104337 |  |
| 2 | Tests: Covered by the row 7, 8, and 22 documents. | Completed | 20261209-104337 | 20261209-104337 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-104337 | 20261209-104337 |  |
| 4 | Documentation: Documented by the row 14-20 documents. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-001 (validated envelope), REQ-002 (continuity), REQ-003 (manifest and pointer)
- **Source issue**: `issues/20261125-093151_ragrem006_rag-artifact-generations.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-205030_ragrem006_rag-artifact-generations.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-101646
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`
