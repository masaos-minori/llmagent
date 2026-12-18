# Implementation procedure: tests/rag/ingestion/test_ingester.py

## Goal

Retarget this test module after candidate A: import `ChunkFactory` from `rag.ingestion.embedding`, replace the 11 `factory._embed_and_store(doc_id, path)` calls with direct `EmbeddingService.embed_and_store` calls, and remove every surviving textual mention of the deleted wrapper (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on anchors and counts — the landed ingestrev008 batch (`2d6b55bc6`) added the two tests the procedure record counts, and the landed batches after it (`a1eb72837`, `f83f0cf86`, `245cb75a4`) edited this file further; anchors re-measured live: imports `from rag.ingestion.chunk_preparation import ChunkFactory` at `:29` and `from rag.ingestion.document_persistence import DocumentStore` at `:31`; the module docstring line "Covers _embed_and_store(), ingest_url_group(), and --force reinsert behavior." at `:4`; the section banner `# ── _embed_and_store() ──...` at `:276`; `TestEmbedAndStore` at `:279` with class docstring "Tests for _embed_and_store(): verifies chunk_index and normalized_content passthrough." at `:280`; inside its 12 tests, `factory = ChunkFactory(ingester._embedding_service, ingester._embed_workers)` at `:311-594` immediately followed by `result = factory._embed_and_store(doc_id, path)` at `:312-595`, and `factory` is used nowhere else in those tests. `ChunkFactory(` now occurs 13 times: 12 in the wrapper tests (the procedure record's 11 + the two 008 tests, of which `test_empty_normalized_content_maps_to_none_in_prepare` at `:363` now exercises the wrapper call directly at `:381`) plus 1 in the `prepare` failure-reason test `test_prepare_records_failure_reason_strings` at `:386` (construction at `:415`, `factory.prepare` call at `:416`).
- Patches in these tests: `patch.object(ingester._client, "post", ...)`, `patch("rag.ingestion.ingester.SQLiteHelper", return_value=fake_db)` and 3 patches of `rag.ingestion.embedding.time.sleep` — all stay unchanged (plan Tests section).
- Cross-batch: satisfied — the ingestrev005 batch `20261218-111732` (`a1eb72837`), ingestrev007 `20261218-114349` (`f83f0cf86`), ingestrev008 `20261218-120233` (`2d6b55bc6`, adding the two 008 tests) and ingestrev009 `20261218-121230` (`245cb75a4`) have all edited this file and landed before this verification; the anchors above are live re-measurements.
- Landing order: candidate A phase (with seq 01, 02, 05, 08) for the `ChunkFactory` import and wrapper retarget; candidate B phase (with seq 03, 04, 06, 09) for the `DocumentStore` import line.

## Design decisions
- Retarget each call to `result = ingester._embedding_service.embed_and_store(doc_id, path)` — the service the test already builds and hands to the factory (REQ-002, plan Tests section); delete the 12 now-unused `factory = ChunkFactory(...)` construction lines inside the wrapper tests. The `ChunkFactory` import itself is retargeted to `from rag.ingestion.embedding import ChunkFactory` and kept: the `prepare` failure-reason test `test_prepare_records_failure_reason_strings` (live `:386`, construction at `:415`) keeps it used, satisfying the test-side import requirement (REQ-001) in this file as well as in `tests/rag/ingestion/test_rag_ingester.py` (seq 08).
- Rewrite the three textual mentions of the deleted wrapper: the `:4` module-docstring coverage line, the `:272` section banner and the `:276` class docstring, naming `EmbeddingService.embed_and_store` instead (REQ-005 grep cleanliness). The class name `TestEmbedAndStore` stays — it names the service method, not the deleted private wrapper (no rename of production classes, REQ-004 of the plan).
- Assertions, fixtures and patches are untouched: this is a call-path retarget, not a behavior change (REQ-002).
- `DocumentStore` import line: point at `rag.ingestion.document_manager` in the candidate B phase.

## Alternatives considered
- Keeping the factory construction and calling `prepare` for a single file instead of the service method: rejected — the tests verify per-chunk passthrough of `chunk_index` and `normalized_content`; routing them through `prepare` would change what is exercised and weaken the assertions the plan forbids changing (REQ-002).

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Candidate A phase: retarget the 11 calls per Design decisions, delete the 11 unused factory constructions, retarget the `ChunkFactory` import to `rag.ingestion.embedding`, rewrite the three wrapper mentions; run `uv run pytest tests/rag/ingestion -q` and `uv run ruff check` before the seq 02 deletion. Candidate B phase: change the `DocumentStore` import to `rag.ingestion.document_manager`.

### Method
- Plan Phases 1 and 2 respectively; text-anchor the edits (the file shifts with the dependency batches' tests).

### Details
- After Phase 1: `rg -n "_embed_and_store" tests` reports nothing (AC-2); collected test count in this file is unchanged (no test added or removed).

## Compatibility considerations
- `rag.ingestion.embedding.time.sleep` patches keep resolving (merge direction chosen for this, plan Step 2 correction); `check_mock_patch_targets.py` stays clean.
- The failure-reason test for `ChunkFactory.prepare` added by the ingestrev008 batch covers the moved `prepare` after the wrapper removal (plan Tests section: no new test here).

## Security considerations
N/A: test call-path retarget.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | read-back | `rg -n "_embed_and_store" scripts tests` | No hits after Phase 1 (AC-2) |
| Retargeted tests | regression | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green, same test count (AC-2) |
| Whole suite | regression | `uv run pytest tests/rag -q` | Green, count unchanged (AC-6) |
| Lint | static | `uv run ruff check` | No unused import (AC-6) |

## Completion criteria
- The 11 tests call the service method directly, no text or import in the file names the deleted wrapper or the old modules, and the suite and lint are green with the same collected count (REQ-001, REQ-002, REQ-003, AC-2).

## Out of Scope
- The class move (seq 01), the module deletions (seq 02, 04), the other import retargets (seq 05, 06, 08, 09), tests of other Plans' features in this file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| Implement the change described in Implementation > Procedure/Method/Details (both phases) | Completed | 20261218-233704 | 20261218-233704 | reconciliation finding: 12 call sites retargeted, one more than the 11 listed (test_prepare_records_failure_reason_strings), removed with its factory construction; rag.ingestion.embedding.time.sleep patch targets kept resolving |
| 2 | Retarget the 11 wrapper tests (no new tests added) | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs handled by seq 10, 11 |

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
- **Requirement ID**: `REQ-001` (import retargeted); `REQ-002` (11 wrapper calls retargeted, assertions unchanged); `REQ-003` (DocumentStore import retargeted)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
