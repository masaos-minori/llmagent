## Goal
- Give the worker count to one owner (`ChunkFactory`), make `EmbeddingService`'s docstring and constructor state only what it owns, and stop reporting a whitespace-only chunk as an embedding failure when no request was attempted.

## Priority
Medium

## Scope
- **In-Scope**:
  - `scripts/rag/ingestion/embedding.py`: delete the `workers` parameter and `self._workers`; correct the module docstring's ownership claim; move the whitespace-only content check out of `get_embedding` into `embed_and_store` and report it as `IngestionFailureReason.VALIDATION_FAILED` before any request; correct `get_embedding`'s docstring (`None` then has one meaning: the retries were exhausted); state the embed request contract's counterpart in a docstring sentence.
  - `scripts/rag/ingestion/ingester.py`: stop passing `self._embed_workers` to `EmbeddingService`; `ChunkFactory` keeps receiving it.
  - Tests for the whitespace case and the constructor, and the three docs that describe the owner, the failure reasons and the config key.
- **Out-of-Scope**: any `config/ingester.toml` value or the code default `4` of `embed_workers` (a configuration decision, left open); the retry loop and backoff; the parallel-execution design in `scripts/rag/ingestion/chunk_preparation.py` (it is read, not edited: its docstring already states it owns the orchestration); the strict reader and the splitter (whether a whitespace-only chunk should be rejected earlier is recorded in UNK-03 and not changed); the query-side `scripts/rag/llm_client.py` `get_embedding`; `shared/vector_validation`; `IngestionFailureReason` members (no new member is added); a split of endpoint outage from malformed response (UNK-04).
- **Dependencies**: no ordering dependency. The ingestrev001 Plan also edits the `EmbeddingService` constructor (adds an optional reader argument) and the same construction call in `ingester.py`; whichever is implemented second updates the call to the first one's shape. The ingestrev011 and ingestrev012 Plans (module docstring miscount; merging small modules) read this file's final shape. Related: the sqlite-default-conflict Issue of the pipeline review for the code-default question.

## Background
At the evidence revision `EmbeddingService.__init__` (`scripts/rag/ingestion/embedding.py`) stores `self._workers`, which no method reads; the module docstring says the class owns the worker count. `ChunkFactory` (`scripts/rag/ingestion/chunk_preparation.py`) receives `workers` and builds `ThreadPoolExecutor(max_workers=self._workers)`; its docstring says it owns the parallel orchestration. `ingester.py` passes `self._embed_workers` to both (`EmbeddingService` at the constructor, `ChunkFactory` in `ingest_url_group`). `ingester.py` reads `int(cfg.get("embed_workers", 4))` while `config/ingester.toml` sets `embed_workers = 1`.

`get_embedding` returns `list[float] | None`: `None` for empty or whitespace-only text (no request) and `None` after `retry_count` exhausted attempts (request error, HTTP status error, malformed response or an invalid element). `embed_and_store` maps every `None` to `EMBEDDING_FAILED`, which `ChunkFactory.prepare` counts in `embed_failed` and which feeds `n_embed_failed`, `chunks_embed_failed` and the consistency report's `embed_failed`. A wrong-size vector is already distinct: it returns `VALIDATION_FAILED` and is not retried.

Step 2 corrections to the Issue's wording:
- Line numbers drifted by one to a few lines (`self._workers` at `embedding.py:41`; the empty check at `:46-47`; the `None` mapping at `:104-117`).
- `EmbeddingService` is constructed once in production (`ingester.py`) and in no test (tests patch `EmbeddingService.get_embedding`, the HTTP client or build a `RagIngester`), so removing `workers` touches one call site.
- The only production caller of `get_embedding` is `embed_and_store`; `tests/rag/ingestion/test_rag_ingestion_pipeline.py` patches it four times with a successful vector, so a changed return contract for the failure case would not affect them.
- The Issue's testing expectation "a request failure after `embed_retry` attempts produces the endpoint-failure reason and is counted in `chunks_embed_failed`" is already met by `tests/rag/ingestion/test_ingester.py` (retry tests with `embed_retry` 2 and 3, and `n_embed_failed == 2` after both chunks fail); the "mutation check: removing the retry loop must fail an existing test" is met by those retry tests. The only missing test is the whitespace-only case.
- The Issue lists `chunk_preparation.py` as a target; nothing in it needs to change (its docstring already matches the owner decision), so it is a reference row.
- Whitespace-only content is reachable only from an artifact the splitter did not write: `_validate_str` in `pipeline_utils.py` rejects an empty string but not a whitespace-only one, and the splitter strips its chunks, so the case is a hand-edited or foreign artifact, not a pipeline output.
- The "shared embed request contract" is documented in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (section on the embed endpoint: request body and response with element rules); the sync ingestion call and the async query call differ in client type and in dimension-check placement by design, so no shared code is proposed.
- `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`.

## Problem
- A parameter and a field that nothing reads widen the class's contract, and the docstring claims ownership the class does not exercise; the same value reaches two collaborators and one of them ignores it.
- `None` from `get_embedding` carries two causes (no request attempted, request attempts exhausted); the whitespace-only case is therefore counted as an embedding failure in `n_embed_failed`, `chunks_embed_failed` and the consistency report though the endpoint was never asked.
- The code default (4) and the configured value (1) disagree; the field being unused hides it.

## Reason for Change
- Dead contract surface of the same class as the query-side vocabulary issues.
- An operator reading `chunks_embed_failed` cannot tell an outage from malformed content; the `IngestionFailureReason` vocabulary exists to carry that distinction.
- A reader who wants to change `embed_workers` looks at the class that says it owns it.

## Implementation Intent
Remove the inert parameter instead of moving the thread pool: the docs already name `ChunkFactory` as the owner and the removal touches one call site (UNK-01, recommendation taken). For the sentinel, take the smallest change that gives each outcome one meaning (UNK-02, recommendation taken): the no-content check moves to the caller, which knows the artifact, and reports `VALIDATION_FAILED` before any request; `get_embedding` then returns `None` only when its retries are exhausted. This avoids a new enum member and a changed return type, keeps every mock of `get_embedding` valid, and splits the counters only for the input that never reached the endpoint. Retry count, backoff and config values are not touched.

## Requirements
- `REQ-001`: `EmbeddingService.__init__` in `scripts/rag/ingestion/embedding.py` takes `(embed_url, retry_count, http_client)`; `self._workers` is deleted; the module docstring lists only what the class owns (embed URL, retry count, HTTP client) and says `ChunkFactory` owns the worker count.
- `REQ-002`: `scripts/rag/ingestion/ingester.py` constructs `EmbeddingService` without `self._embed_workers`; `ChunkFactory(self._embedding_service, self._embed_workers)` is unchanged, so the value is supplied to exactly one collaborator.
- `REQ-003`: `get_embedding` no longer special-cases empty text; its docstring says it returns `None` only when all `retry_count` attempts failed. `embed_and_store` checks `not content.strip()` after reading the artifact and returns `IngestionFailureReason.VALIDATION_FAILED` with one warning (same `extra` keys as the other warnings) without calling `get_embedding`; every other branch, the retry loop, the backoff and `PreparedChunk` construction are unchanged.
- `REQ-004`: Counters keep their meaning except for the no-request case: `chunks_embed_failed`, `n_embed_failed` and the consistency report's `embed_failed` count only chunks whose embedding request was attempted and failed; a whitespace-only chunk is counted in `chunks_failed` (it is a failed file) and not in the embed counters. `IngestionFailureReason` gains no member.
- `REQ-005`: Tests: a whitespace-only chunk through `embed_and_store` returns `VALIDATION_FAILED`, makes no HTTP request and is not counted in `n_embed_failed`; a group whose chunks fail after `embed_retry` attempts still counts `n_embed_failed` (existing tests unchanged and green); a mutation of the retry loop (one attempt instead of `retry_count`) fails an existing retry test.
- `REQ-006`: `embedding.py` carries one docstring sentence naming the endpoint contract's documentation and the query-side counterpart (`rag.llm_client.get_embedding`), so the request shape is stated by reference and not maintained twice.
- `REQ-007`: Docs: `rag_02_04_ingestion_pipeline-ingester.md` states `ChunkFactory` owns the worker count and which outcomes `embed_and_store` reports (a whitespace-only chunk is a validation failure, not an embedding failure); `rag_05_04-error-handling-reference.md` records the no-content reason; `rag_05_01-configuration-reference.md` notes that `embed_workers` is read once, by the parallel-execution owner, and that the code default differs from the configured value pending the value decision.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | Modify | Delete the inert worker count, move the no-content check to the caller, correct two docstrings | REQ-001, REQ-003, REQ-004, REQ-006; AC-1, AC-2, AC-4 | Verified: `self._workers` assigned at `embedding.py:41` and read nowhere; empty check at `:46-47`; `None` mapping at `:104-117`; file is 5282 B; `ChunkFormatError` and `VALIDATION_FAILED` already used (checked in Step 3) | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Verified |
| `scripts/rag/ingestion/ingester.py` | Modify | Construct `EmbeddingService` without the worker count | REQ-002; AC-3 | Verified: constructor call at `ingester.py:181-183`; `ChunkFactory(self._embedding_service, self._embed_workers)` at `:404`; `embed_workers` default `4` at `:171` is not changed; file is 26691 B (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify | Add the whitespace-only case beside the retry and embedding-failure tests | REQ-005; AC-5 | Verified: retry tests at `test_ingester.py:436-513` (recorded as `:440-513` at the evidence revision; re-anchored 20261218) and `n_embed_failed` assertions at `:785`, `:896`, `:963`, `:1021`, `:1046`; no whitespace-only test exists (re-verified 20261218) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Worker-count owner and the `embed_and_store` outcome vocabulary | REQ-007; AC-6 | Verified: line 57 names `chunk_preparation.py` as the parallel owner; lines 88-96 document the embed request and response (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Record the no-content reason in the RagIngester table | REQ-007; AC-6 | Verified: the RagIngester table lists the embedding retry and retry-limit rows and no no-content row (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | `embed_workers` is read once, by the parallel owner; the code default differs from the configured value | REQ-007; AC-6 | Verified: line 55 lists `embed_workers` among the ingestion keys and does not state the owner or the default mismatch (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_preparation.py` | `ChunkFactory` owns the thread pool and the `embed_failed` counting; its docstring already states the owner, so it needs no change | REQ-001, REQ-004 |
| `config/ingester.toml` | Carries `embed_workers = 1`; no value changes in this Plan | REQ-007 |
| `scripts/rag/enums.py` | `IngestionFailureReason` members; no member is added | REQ-003 |
| `scripts/rag/llm_client.py` | Query-side `get_embedding`; named by reference only | REQ-006 |
| `scripts/rag/ingestion/pipeline_utils.py` | `_validate_str` rejects an empty `content` but not a whitespace-only one | REQ-003 |
| `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Patches `EmbeddingService.get_embedding` with a successful vector; must stay valid | REQ-003 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "_workers|workers" scripts/rag/ingestion/embedding.py` reports no code hit (a docstring sentence naming `ChunkFactory` as the owner is allowed); `EmbeddingService` has no field that no method reads.
- `AC-2` (REQ-003, REQ-006): `get_embedding` has no empty-text branch and its docstring names the single `None` meaning; `embed_and_store` returns `VALIDATION_FAILED` for whitespace-only content with no HTTP request.
- `AC-3` (REQ-002): `rg -n "_embed_workers" scripts/rag/ingestion/ingester.py` shows one use as a constructor argument (to `ChunkFactory`) besides its definition.
- `AC-4` (REQ-004): `IngestionFailureReason` has the same members as before; the embed counters do not count the no-request case.
- `AC-5` (REQ-005): the whitespace-only test passes and fails when the check is removed (the empty text would be sent to the fake client, which records a call); the existing retry and `n_embed_failed` tests pass unmodified; reducing the loop to one attempt fails a retry test.
- `AC-6` (REQ-007): the three docs read back intent-level; `uv run python tools/run_validation_gates.py` passes.
- `AC-7` (all): `uv run pytest tests/rag/ingestion -q` green with the count delta recorded; `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag/ingestion` reports no new name; `diff-cover --fail-under=90`.

## Tests
- `REQ-005`: in `tests/rag/ingestion/test_ingester.py` add `test_whitespace_only_chunk_is_validation_failed_without_request` next to the embedding-failure tests: a group with one whitespace-only chunk and one normal chunk through `ingest_url_group` with a counting fake HTTP client — the whitespace-only file is routed as `validation_failed`, the fake client receives a request only for the normal chunk, and `n_embed_failed == 0`.
- Existing coverage kept: retry tests (`embed_retry` 2 and 3), wrong-size routing, `n_embed_failed` assertions.
- Mutation checks recorded as evidence: (1) delete the whitespace check in `embed_and_store` — the new test fails; (2) run one attempt instead of `retry_count` — a retry test fails.
- Coverage: `embedding.py` and `ingester.py` are measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: parallel embedding is owned by `ChunkFactory` and `embed_workers` reaches only it; `embed_and_store` reports a whitespace-only chunk as a validation failure (no request) and an exhausted retry as an embedding failure (REQ-007).
- `docs/21_rag/rag_05_04-error-handling-reference.md`: add the no-content outcome to the RagIngester table.
- `docs/21_rag/rag_05_01-configuration-reference.md`: `embed_workers` is read once by the parallel-execution owner; the code default differs from the configured value until the value decision is made.
- Intent-level wording; no line numbers.

## Assumptions
- Removal is the smaller ownership change and matches the existing docs (UNK-01).
- A whitespace-only chunk is a malformed artifact (it has no text to embed), so `VALIDATION_FAILED` is the right existing reason; adding `NO_CONTENT` would grow the enum and its documentation for a case the pipeline does not produce.
- The behavior change is limited to the embed counters for a whitespace-only artifact; the counter's meaning ("embedding requests that failed") is restored, which the Issue allows when the reason split is approved: approval is taken here as the recommendation (UNK-02) and surfaced in the report.
- Step 8b overlap judgments: ingestrev001 Plan edits the same `EmbeddingService` constructor and `ingester.py` construction call (adds an optional reader argument): compatible, any order, the second implementer updates the call; ingestrev003 and ingestrev004 Plans edit other statements of `ingester.py`: compatible.
- Re-verification 20261218: `check_evidence_freshness.py` reports 19 unchanged / 0 changed; all anchors re-checked live and hold: `embedding.py` `workers` parameter `:35`, `self._workers` `:41`, the `not text or not text.strip()` check at `:46-47`, the `None`-to-`EMBEDDING_FAILED` mapping at `:104-117` (file 5282 B); `ingester.py` code default `4` at `:171`, the `EmbeddingService(...)` construction at `:181-183`, `ChunkFactory(self._embedding_service, self._embed_workers)` at `:404` (file 26691 B); `chunk_preparation.py` `self._workers` `:33` and `ThreadPoolExecutor(max_workers=self._workers)` `:43`; `config/ingester.toml` `embed_workers = 1` at `:54`; `rag_02_04:57` names `chunk_preparation.py` as the parallel owner and `:88-96` documents the embed request/response contract; `rag_05_04` RagIngester table (`:126`-`:133`) carries the embedding-retry row (`:130`) and no no-content row; `rag_05_01:55` lists `embed_workers` without an ownership statement. Current baselines: `tests/rag/ingestion` collects 563 tests and `uv run mypy scripts` checks 500 source files (the Step 2 recorded 530 and 503 were accurate at the evidence revision `632771286`).
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`; `config/ingester.toml` is not edited.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Delete the `workers` parameter or move parallel execution into `EmbeddingService`? | No document decides | Recommendation recorded and taken: delete. `rag_02_04` already names `ChunkFactory` as the owner and `ChunkFactory`'s docstring agrees; the move would change two classes and the docs | False |
| UNK-02 | Which failure vocabulary distinguishes no-content from endpoint failure, and is the counter split approved? | No document defines the counters' treatment of no-request chunks | Recommendation recorded and taken: reuse `VALIDATION_FAILED` for no-content (decided in the caller) and keep `EMBEDDING_FAILED` for exhausted retries; the split applies only to a whitespace-only chunk; no enum member added | False |
| UNK-03 | Is a whitespace-only chunk a possible splitter output, and should it be rejected earlier by the strict reader? | Splitter strips chunks and drops short ones; the reader accepts any non-empty string | Recommendation recorded and taken: do not change the reader or the splitter (the reader is shared with the writer side); handle at the embedding boundary. If a splitter path ever produces one, the new test and the warning make it visible | False |
| UNK-04 | Should an endpoint outage be distinguished from a malformed endpoint response? | Both are retried and end as `EMBEDDING_FAILED`; no document asks for the split | Recommendation recorded and taken: keep one reason (the operator action is the same: check the embed endpoint); revisit only if the failure log shows the need | False |
| UNK-05 | Is `embed_workers = 1` an operational decision or a placeholder, and is the code default `4` approved? | Not determinable from the source | Out of scope by the Issue's constraint; recorded in `rag_05_01` as an open value decision; no value changes here | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | Modify | Medium: constructor and one new branch | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/ingester.py` | Modify | Low: one call argument | 4 | High (98% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: one new test | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Low: one table row | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low: one sentence | 10 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: six target rows across two source modules, one test module and three docs; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: no import is added or removed (`embedding.py` keeps its imports; `IngestionFailureReason` is already imported there); no cycle; `lint-imports` unaffected.
- Consumer scan: `EmbeddingService` is constructed by `RagIngester.__init__` only; `get_embedding` is called by `embed_and_store` only and patched by four tests; `embed_and_store` is called by `ChunkFactory._embed_and_store` only.
- Data ownership: `ChunkFactory` owns the worker count and the pool; `EmbeddingService` owns the request, the retry and the artifact-to-vector step.
- Error handling: the retry loop's exception set and backoff are unchanged; the new branch returns a reason like the other branches and raises nothing.
- Predictable fallout checks: `radon` — `embed_and_store` gains one branch and loses none (checked at implementation, must stay below C); `vulture` — no new unused name; module sizes far under the gate; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; the phases are independently green.

## Implementation steps
1. **Phase 1: Failing test first**
   - [ ] Add the whitespace-only test to `tests/rag/ingestion/test_ingester.py`; run it and record that it fails against the current code (REQ-005).
2. **Phase 2: Owner and sentinel**
   - [ ] In `scripts/rag/ingestion/embedding.py` delete `workers`/`self._workers`, move the no-content check into `embed_and_store`, correct the docstrings and add the contract-reference sentence; update the construction in `scripts/rag/ingestion/ingester.py`; run the new test green and `uv run pytest tests/rag/ingestion -q`; run both mutation checks (REQ-001, REQ-002, REQ-003, REQ-004, REQ-006).
3. **Phase 3: Documentation**
   - [ ] Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_05_04-error-handling-reference.md` and `docs/21_rag/rag_05_01-configuration-reference.md`; run the docs gates (REQ-007).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run vulture --min-confidence 80 scripts/rag/ingestion`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-7).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/embedding.py` | Unit and ingestion-level tests with a fake HTTP client | `uv run pytest tests/rag/ingestion/test_ingester.py -q` | Green; whitespace-only test passes; retry tests unchanged |
| `scripts/rag/ingestion/ingester.py` | Pipeline tests | `uv run pytest tests/rag/ingestion -q` | Green |
| Readback | Dead field removal | `rg -n "workers" scripts/rag/ingestion/embedding.py`; `rg -n "_embed_workers" scripts/rag/ingestion/ingester.py` | No code hit in `embedding.py`; one constructor use in `ingester.py` |
| Whole change | Type, lint, import contracts, size, dead code, coverage | `uv run mypy scripts`; `uv run ruff check`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run vulture --min-confidence 80 scripts/rag/ingestion`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the embed counters change for a whitespace-only artifact, and a dashboard or test pins the old count → **Mitigation**: only a hand-edited or foreign artifact reaches the branch; no test pins it (existing `n_embed_failed` tests use failing requests); the change is stated in the docs and the report.
- **Risk**: removing the empty guard from `get_embedding` lets another caller send an empty request → **Mitigation**: `embed_and_store` is its only caller (verified); the docstring states the precondition.
- **Risk**: the ingestrev001 Plan changes the same constructor → **Mitigation**: recorded as compatible in Assumptions; the second implementer adapts the call and runs the pipeline tests.
- **Risk**: the code default `4` keeps disagreeing with the configured `1` → **Mitigation**: recorded in `rag_05_01` and UNK-05; the value decision is left to the owner.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Failing test first | Completed | — | 20261218-180521 |  |
| 2 | Owner and sentinel | Completed | — | 20261218-180521 |  |
| 3 | Documentation | Completed | — | 20261218-180521 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-111732_01_scripts_rag_ingestion_embedding.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-111732_02_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-111732_03_tests_rag_ingestion_test_ingester.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-111732_04_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-111732_05_docs_21_rag_rag_05_04-error-handling-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-111732_06_docs_21_rag_rag_05_01-configuration-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-180140
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/ingester.py`, `tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`, `docs/21_rag/rag_05_01-configuration-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (delete workers and self._workers; fix docstring); confirmed: field unread | `scripts/rag/ingestion/embedding.py` | 2 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent (replace the None sentinel); no-content case is the ambiguous one, confirmed at embedding.py | `scripts/rag/ingestion/embedding.py` | 2 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Derived from confirmed evidence |
| REQ-004 | Constraints (counters keep their meaning unless the split is approved); recommendation taken | `scripts/rag/ingestion/embedding.py` | 2 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes (state the request shape in one place or reference it) | `scripts/rag/ingestion/embedding.py` | 2 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (workers supplied to exactly one collaborator); confirmed at ingester.py | `scripts/rag/ingestion/ingester.py` | 2 | AC-3 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; retry and n_embed_failed tests already exist, whitespace case missing | `tests/rag/ingestion/test_ingester.py` | 1 | AC-5 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-007 | Documentation Impact | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 3 | AC-6 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/21_rag/rag_05_04-error-handling-reference.md` | 3 | AC-6 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact | `docs/21_rag/rag_05_01-configuration-reference.md` | 3 | AC-6 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-111732 -->
