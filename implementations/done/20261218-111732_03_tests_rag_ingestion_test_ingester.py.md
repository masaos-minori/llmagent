## Goal

Pin the no-request validation failure and the corrected constructor shape with tests in `tests/rag/ingestion/test_ingester.py` (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the file changed since the evidence revision `632771286` (batches `20261218-103626` and `20261218-110544` added tests). Re-anchored live: `test_retry_success` at `:504`, `test_network_error_during_retry` at `:551`, `test_dimension_mismatch_on_retry` at `:577`; `n_embed_failed` assertions at `:853`, `:964`, `:1031`, `:1089`, `:1114`; `TestEmbedAndStore` at `:277`, `TestPartialFailureHandling` at `:905`, `TestGroupValidation` at `:1172`; fixtures `_make_ingester` (`:239`), `_fake_embed_resp` (`:253`), `_make_ingester_with_retry` (`:260`), `_write_chunk` (`:181`), `_DEFAULT_CHUNK` (`:178`), `_error_reasons` and `_route_capture` (rejection-routing helpers used by `TestPartialFailureHandling`); no whitespace-only test exists; `inspect` and `EmbeddingService` are not yet imported (file 71259 B).
- Superseded record — Re-verified 20261218 at the planning pass: the file was unchanged since the evidence revision `632771286`; anchors held: the retry tests `test_retry_success` at `:436`, `test_network_error_during_retry` at `:483`, `test_dimension_mismatch_on_retry` at `:509` (recorded as `:440-513` at the evidence revision; 4-line drift since); the `n_embed_failed` assertions at `:785`, `:896`, `:963`, `:1021`, `:1046`; `TestEmbedAndStore` at `:275`, `TestPartialFailureHandling` at `:837`, `TestGroupValidation` at `:1104`; fixtures `_make_ingester` (`:237`), `_fake_embed_resp` (`:251`), `_make_ingester_with_retry` (`:258`), `_write_chunk` and `_DEFAULT_CHUNK`; no whitespace-only test exists (re-verified).
- Landing order: this row lands first (plan Phase 1, failing-test-first): run the new test against the current code and record its failure (the whitespace-only chunk is today accepted by `get_embedding`'s guard and reaches the counting fake client) before seq 01/02 flip it green.
- Cross-batch: the ingestrev004 batch `20261218-110544` seq 05 adds the `source_type` tests to this file; different test classes, compatible in any landing order.

## Design decisions
- `test_whitespace_only_chunk_is_validation_failed_without_request` (new), the plan Tests section's name, placed beside the embedding-failure tests in `TestPartialFailureHandling`: a group of one whitespace-only chunk (`dataclasses.replace(_DEFAULT_CHUNK, content="   ")` written with `_write_chunk`) and one normal chunk through `ingest_url_group`, with the fake `post` as a counting `side_effect` wrapper around `_fake_embed_resp()`; assertions: the whitespace-only file is routed with the validation-failure reason (rejection-routing shape as asserted in `TestGroupValidation`), `post` was called exactly once (only the normal chunk), and `result.n_embed_failed == 0` (plan Tests design, taken).
- Constructor pin `test_embedding_service_has_no_workers_parameter` (new): `inspect.signature(EmbeddingService.__init__).parameters` contains no `workers` entry — the plan Scope names "tests for the whitespace case and the constructor"; the name is procedure-level because the plan Tests section does not name it.
- Existing tests stay unedited: the retry tests and all five `n_embed_failed` assertions are the regression net for REQ-004/AC-5.

## Alternatives considered
- A unit test calling `EmbeddingService.embed_and_store` directly: rejected — the plan Tests section pins the case through `ingest_url_group`, which also proves the counter exclusion (`n_embed_failed == 0`) and the routing at the pipeline level.

## Implementation
### Target file
`tests/rag/ingestion/test_ingester.py`

### Procedure
- Add `test_whitespace_only_chunk_is_validation_failed_without_request` (new) per Design decisions, beside the `n_embed_failed` assertions in `TestPartialFailureHandling` (re-anchor by test name).
- Add `test_embedding_service_has_no_workers_parameter` (new) near `TestEmbedAndStore`; add the `inspect` import if not present.
- No existing test is edited.

### Method
- Plan Phase 1; record the recorded-red run in the commit message, then re-run green after seq 01/02 land.

### Details
- The counting wrapper is the AC-5 mechanism: removing the guard in `embed_and_store` makes the fake client see a second call and the test fails (mutation evidence is recorded by seq 01's Validation plan; this row only supplies the test).

## Compatibility considerations
- The new test adds 1 to `tests/rag/ingestion` and 2 to the file's class counts (constructor test included); the directory baseline 563 and full-suite baseline are recorded at implementation time per AC-7.
- No fixture or helper changes: `_write_chunk`, `_payload`-style chunk dataclasses and the `patch.object(ingester._client, "post", ...)` pattern accept the new case unchanged.

## Security considerations
N/A: test-only change (tmp_path artifacts).

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester.py` | pipeline-level test with counting fake client | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Red before seq 01/02 (recorded), green after (AC-5) |
| Existing coverage | unchanged tests | `uv run pytest tests/rag/ingestion/test_ingester.py -q -k "retry or embed_failed"` | Green unmodified (AC-5) |
| Suite delta | directory run | `uv run pytest tests/rag/ingestion -q` | Green with the recorded count delta |

## Completion criteria
- The whitespace-only chunk is routed as a validation failure with exactly one HTTP request in the group and `n_embed_failed == 0`; the constructor exposes no `workers` parameter; the retry and `n_embed_failed` tests pass unmodified (AC-5).

## Out of Scope
- The production changes (seq 01/02); the docs (seq 04-06); the retry-loop mutation run (recorded by seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 (red-first run recorded) |
| 2 | Add/update tests per Validation plan (this file is a test owner) | Completed | — | — | implemented and validated 20261218 (red-first run recorded) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 (red-first run recorded) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation owned by seq 04-06 |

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
- **Requirement ID**: `REQ-005` (whitespace-only test; constructor test)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `tests/rag/ingestion/test_ingester.py`
