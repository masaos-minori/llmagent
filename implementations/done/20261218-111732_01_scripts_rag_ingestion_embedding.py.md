## Goal

Make `scripts/rag/ingestion/embedding.py` state only what `EmbeddingService` actually owns: delete the inert worker count, move the no-content decision to the caller with its own reason, and fix the three docstring claims (REQ-001, REQ-003, REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218 (implementation pass): the file changed since the evidence revision `632771286` — remote commit `c16f60dca` added the `read_chunk` constructor parameter and its docstring sentence. Re-anchored live: the `workers: int` parameter at `:36`, `self._workers = workers` at `:47` (still read nowhere), the module docstring ownership claim at `:6-7`, the empty-text branch at `:53-54`, the `None`-to-`EMBEDDING_FAILED` mapping at `:108-121`, the `VALIDATION_FAILED` blob-size return at `:122-137`, and the `PreparedChunk` construction at `:138-146` (file 5484 B). The `read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json` parameter (`:38`) stays; only `workers` is deleted (file now 5484 B).
- Superseded record — Re-verified 20261218 at the planning pass: the file was unchanged since the evidence revision `632771286`; anchors held: the `workers: int` parameter at `:35` and `self._workers = workers` at `:41` (`self._workers` is read nowhere in the file), the module docstring ownership claim "owns the embed URL, retry count, worker count, and HTTP client" at `:6-7`, the empty-text branch `if not text or not text.strip(): return None` at `:46-47`, the `None`-to-`IngestionFailureReason.EMBEDDING_FAILED` mapping at `:104-117` (warning with `extra` keys `doc_id`, `url`, `source_type`, `stage_name`), the `VALIDATION_FAILED` return for a rejected blob size at `:120-131`, and the `PreparedChunk` construction at `:132-141` (file 5282 B; `ChunkFormatError` and `VALIDATION_FAILED` already imported/used).
- Counter mechanics live in `scripts/rag/ingestion/chunk_preparation.py`: `embed_failed` increments only for `IngestionFailureReason.EMBEDDING_FAILED` (`:59-60`) while every failure reason is appended to `failed_paths` (`:61`), so returning `VALIDATION_FAILED` from `embed_and_store` needs no change there — the whitespace-only chunk is counted as a failed file, not an embedding failure (REQ-004; the file is a Reference File, no edit).
- Landing order: the whitespace test (seq 03, plan Phase 1) lands red before this row flips it green (plan Phase 2). Cross-batch: the ingestrev001 batch `20261218-101924` adds an optional reader argument to this constructor and the `ingester.py` construction call; compatible in any order (plan Assumptions) — if that batch lands first, delete only `workers` and keep the reader argument, re-anchoring by parameter name.
- `tests/rag/ingestion/test_rag_ingestion_pipeline.py` patches `EmbeddingService.get_embedding` with a successful vector (its `get_embedding` patches, `:254-302` area): keeping the `None`-on-exhausted-retries return type keeps those mocks valid (plan Reference Files).

## Design decisions
- `UNK-01` (taken): delete the parameter rather than move the thread pool — `rag_02_04` already names `chunk_preparation.py` as the parallel owner and `ChunkFactory`'s docstring agrees.
- `UNK-02` (taken): reuse `IngestionFailureReason.VALIDATION_FAILED` for the no-content case, decided in `embed_and_store` (the caller that knows the artifact); `get_embedding` keeps `None` with a single meaning; no enum member is added and the return type is unchanged (plan Implementation Intent).
- The new guard reads `not content.strip()` after the artifact read, before `self.get_embedding(content)` at `:104`, and logs one warning with the same `extra` key set as the neighboring warnings (REQ-003).
- Docstring corrections (REQ-001, REQ-003, REQ-006): the module docstring lists only embed URL, retry count and HTTP client and states `ChunkFactory` owns the worker count; `get_embedding`'s docstring states it returns `None` only when all `retry_count` attempts failed (its precondition: non-empty text); one sentence names the endpoint contract's documentation (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` section 4.4) and the query-side counterpart `rag.llm_client.get_embedding`, so the request shape is stated by reference (REQ-006).

## Alternatives considered
- Adding a dedicated no-content enum member: rejected (`UNK-02`) — the enum's documentation and every reason-handling table would grow for a case the pipeline does not normally produce.
- Moving the whitespace check into `pipeline_utils.py`'s strict reader: rejected (`UNK-03`) — the reader is shared with the writer side and a whitespace-only splitter output has never been observed; the embedding boundary is the narrow fix.

## Implementation
### Target file
`scripts/rag/ingestion/embedding.py`

### Procedure
- Delete the `workers: int` parameter (`:35`) and the `self._workers = workers` assignment (`:41`).
- Delete the empty-text branch (`:46-47`) from `get_embedding`.
- In `embed_and_store`, after the content read and before `embedding = self.get_embedding(content)` (`:104`), add: `if not content.strip():` -> log one `logger.warning` (message `chunk content empty for %s: %r` with the same `extra` keys as the neighboring warnings) and `return IngestionFailureReason.VALIDATION_FAILED`.
- Rewrite the module docstring ownership sentence (`:6-7`), the `get_embedding` docstring (`:45`) and add the contract-reference sentence per Design decisions; the retry loop, backoff, exception set and `PreparedChunk` construction are untouched.

### Method
- Plan Phase 2; run with seq 02 (the construction update) so seq 03's red test turns green at the same commit boundary.

### Details
- Mutation evidence recorded in the implementation commit message (plan Tests section): deleting the new guard must fail `test_whitespace_only_chunk_is_validation_failed_without_request` (new) (seq 03), and running one attempt instead of `retry_count` must fail an existing retry test (`test_retry_success` family, seq 03 row's anchors). Restore the code; do not commit the flipped states.
- After this row `rg -n "workers" scripts/rag/ingestion/embedding.py` reports no code hit; a docstring sentence naming `ChunkFactory` as the owner is the allowed remainder (AC-1).

## Compatibility considerations
- `EmbeddingService` is constructed only by `RagIngester.__init__` (seq 02 updates it in the same phase); `get_embedding` is called only by `embed_and_store` and patched by four pipeline tests that stay valid (plan Design consumer scan).
- `radon`: `embed_and_store` gains one branch and must stay below C; module size stays far under the 32768 B gate; no import changes, so `lint-imports` is unaffected.
- `vulture`: deleting a dead field removes dead code; no new unused name appears.

## Security considerations
N/A: predicate and ownership change; no new input handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | ingestion-level tests with a fake HTTP client | `uv run pytest tests/rag/ingestion/test_ingester.py tests/rag/ingestion/test_rag_ingestion_pipeline.py -q` | Green; whitespace test passes; retry tests unchanged (AC-2, AC-5) |
| Readback | rg | `rg -n "workers" scripts/rag/ingestion/embedding.py` | No code hit (AC-1) |
| Counters | existing assertions | `uv run pytest tests/rag/ingestion -q -k "embed_failed"` | Green; embed counters unchanged for attempted-request failures (AC-4) |
| Mutation checks | plan Tests section | flip and restore as described | Both mutations witnessed failing; recorded |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run radon cc`; `uv run python tools/check_module_size.py` | Green |

## Completion criteria
- `EmbeddingService.__init__` takes `(embed_url, retry_count, http_client)`; `get_embedding` has no empty-text branch and its docstring names the single `None` meaning; `embed_and_store` returns `VALIDATION_FAILED` for whitespace-only content with no HTTP request; `IngestionFailureReason` is unchanged (AC-1, AC-2, AC-4).

## Out of Scope
- The construction call edit in `ingester.py` (seq 02); the tests (seq 03); the docs (seq 04-06); `chunk_preparation.py` and `pipeline_utils.py` (reference only); config values and retry semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: tests owned by seq 03; mutation flips recorded per Validation plan | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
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
- **Requirement ID**: `REQ-001` (constructor and module docstring); `REQ-003` (no-content decision); `REQ-004` (counter meaning); `REQ-006` (contract-reference sentence)
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180140_ingestrev005_embedding-service-dead-workers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-111732
- **Related target files**: `scripts/rag/ingestion/embedding.py`
