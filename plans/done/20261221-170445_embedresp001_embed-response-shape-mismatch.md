## Goal
- Make every consumer of the embed endpoint read the vector from the response shape the endpoint now returns, through one shared parsing owner, while the documented object shape keeps working.

## Priority
High

## Scope
- **In-Scope**: One shared decode helper and one shared shape normalizer (a flat vector from the object shape and from the list-of-objects shape with one nested pooled vector); their use by the ingestion embedder, the RAG query embedder, the memory embedding client, and the benchmark probe; unit tests for each; the two documentation statements of the response contract; a live probe of the changed benchmark tool as verification.
- **Out-of-Scope**: Running the embed-workers benchmark itself, choosing or writing the `embed_workers` value, and the three procedures that wait for that value; restarting, reconfiguring, or upgrading the embed server and its pooling or output options; changing the embedding dimension, the model, or the stored vector format; batch requests with several inputs per call; any change to the request body, the endpoint path, the retry policy, or the element and length checks.
- **Dependencies**: This Plan has no predecessor. The pending `embed_workers` benchmark Plan (id `embedw001`) cannot run its live benchmark until this Plan lands, and the three value-finalization procedures of that Plan wait behind that benchmark; the order is this Plan, then the live benchmark, then those procedures. No other open issue or Plan covers the response shape (checked with `view_workitem.py list --dir all --since 20261101 --grep` in Step 2).

## Background
- On 2026-12-21 the configured embed host answered `POST /embedding` with HTTP 200 and the body `[{"index": 0, "embedding": [[<1024 floats>]]}]`: a top-level list with one object, and a vector nested one level deeper than a flat list. Inputs of one token and of several tokens returned the same outer length of 1, so the endpoint returns one pooled vector per request. The inner length 1024 equals `memory_embed_dim` in `config/agent.toml` (Operationally observed, 2026-12-21).
- The documented contract is a single object, `Response: {"embedding": [float, ...]}`, in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` line 98 (Documentation only).
- Four code paths read the response as an object and take the `embedding` key: `EmbeddingService.get_embedding` in `scripts/rag/ingestion/embedding.py` (lines 67-68), `get_embedding` in `scripts/rag/llm_client.py` (line 292), `_fetch_embedding` in `scripts/agent/memory/embedding_client.py` (lines 65-66), and `probe_endpoint` in `tools/run_embed_workers_benchmark.py` (lines 205-208) (Explicit in code).
- `parse_http_json` in `scripts/shared/json_utils.py` raises `ValueError` when the parsed body is not a dict, so a list body fails before the `embedding` key is read (Explicit in code). The benchmark probe aborted with `probe response malformed: missing or empty 'embedding' field` on 2026-12-21, which stopped Phase 2 of the `embed_workers` benchmark Plan (Operationally observed).
- An earlier blocker of that Plan, `POST /v1/embeddings` answering 501, was resolved on the host; this mismatch was the next failure found.

## Problem
- Against the current endpoint the object-only parsers cannot read a valid response. Ingestion embedding would fail every attempt (the `ValueError` is caught and retried, then the chunk ends as an embedding failure), the memory embedding client would classify the response `INVALID_RESPONSE` and run without vectors, RAG query embedding would raise `ValueError`, and the probe of the benchmark tool aborts (Strongly implied by code for the first three; Operationally observed for the probe).
- The live benchmark that must precede the `embed_workers` value cannot run.

## Reason for Change
- Embeddings are the basis of vector search in RAG and memory, so the mismatch silently degrades or blocks correctness-relevant paths in production.
- It blocks a pending Plan whose value-finalization unit cannot complete without a successful benchmark.
- The fix accepts both shapes, so it is correct whichever shape a deployed host returns and does not depend on guessing the server version.

## Implementation Intent
- Give response reading one owner in the `shared` layer instead of four copies of the object assumption. Two small functions: a decode helper that returns any JSON value (the existing `parse_http_json` keeps its dict-only contract for its other callers), and a shape normalizer next to the existing embedding vector contract that returns the flat vector from the accepted shapes or reports that the shape is unrecognized.
- Each consumer keeps its own exception type, failure classification, retry semantics, and the element and length checks that follow; only the step from decoded body to candidate vector changes.
- The accepted shapes are the object with a flat vector (current documented shape), and a list holding exactly one object whose `embedding` is a flat vector or holds exactly one inner vector. Everything else stays a deterministic failure.

## Requirements
- `REQ-001`: A decode helper in `scripts/shared/json_utils.py` returns the decoded JSON value of an HTTP response of any type, and raises `ValueError` for an undecodable body exactly as `parse_http_json` does.
- `REQ-002`: A normalizer in `scripts/shared/vector_validation.py` returns the flat candidate vector for the object shape and for the list-of-one-object shape, with a flat vector or exactly one nested inner vector, and returns `None` for every other shape (empty list, several objects, several inner vectors, missing or non-list `embedding`, empty vector, a non-container payload).
- `REQ-003`: The ingestion embedder `scripts/rag/ingestion/embedding.py` reads the vector through the helpers; its retry, failure, and element-check behavior is unchanged.
- `REQ-004`: The RAG query embedder `scripts/rag/llm_client.py` reads the vector through the helpers; it still raises `ValueError` for an unrecognized shape, a wrong length, or a bad element.
- `REQ-005`: The memory embedding client `scripts/agent/memory/embedding_client.py` reads the vector through the helpers; an undecodable or unrecognized response is still `INVALID_RESPONSE`.
- `REQ-006`: The benchmark probe `tools/run_embed_workers_benchmark.py` reads the vector through the normalizer so it passes against the current endpoint and still aborts with a named reason for any other shape.
- `REQ-007`: The documentation states both accepted shapes, which one the current endpoint returns, and that anything else is a failure.
- `REQ-008`: The change is verified: the full suite and the diff coverage of the changed `scripts/` lines pass, and the probe of the benchmark tool passes against the live host.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/json_utils.py` | Modify to add the decode helper next to `parse_http_json`, raising `ValueError` for an undecodable body. | `parse_http_json` rejects a non-dict body (`raise ValueError(f"Expected JSON dict ...")`), so a list body cannot be read through it. | REQ-001; AC-1 | `scripts/shared/json_utils.py` `parse_http_json` lines 146-167 with the `isinstance(data, dict)` check (checked in Step 2) | `tests/shared/test_json_utils.py` | Verified |
| `tests/shared/test_json_utils.py` | Modify to add the decode helper cases: object, list, scalar, invalid JSON, non-bytes content. | `TestParseHttpJson` (line 1052) covers only the dict-returning function. | REQ-001; AC-1 | `tests/shared/test_json_utils.py` `class TestParseHttpJson` line 1052 (checked in Step 2) | itself | Verified |
| `scripts/shared/vector_validation.py` | Modify to add the shape normalizer, returning the flat candidate vector or `None`, and export it in `__all__`. | The module is the one embedding vector contract but holds no rule for the response wrapper; four callers each read an object key. | REQ-002; AC-2, AC-3 | `scripts/shared/vector_validation.py` `__all__` lines 25-31 and `first_element_violation` line 76 (checked in Step 2) | `tests/shared/test_vector_validation.py` | Verified |
| `tests/shared/test_vector_validation.py` | Modify to add the normalizer cases for both accepted shapes and each rejected shape. | The tests cover `first_element_violation` and `blob_violation` only. | REQ-002; AC-2, AC-3 | `tests/shared/test_vector_validation.py` `class TestFirstElementViolation` line 22, `class TestBlobViolation` line 82 (checked in Step 2) | itself | Verified |
| `scripts/rag/ingestion/embedding.py` | Modify `EmbeddingService.get_embedding` to decode with the helper and take the vector from the normalizer, keeping its `ValueError` retry path. | It reads `data.get("embedding")` from a dict-only parse. | REQ-003; AC-4 | `scripts/rag/ingestion/embedding.py` `get_embedding` line 55, `data = parse_http_json(resp)` line 67, `data.get("embedding")` line 68, `except (httpx.RequestError, httpx.HTTPStatusError, ValueError)` (checked in Step 3) | `tests/rag/ingestion/test_ingester.py` | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify to add a case where the embed response is the list shape and the embedding succeeds, and one rejected shape that keeps the failure path. | `_fake_embed_resp` builds only `{"embedding": ...}` (`resp.content = orjson.dumps({"embedding": embedding})`). | REQ-003; AC-4 | `tests/rag/ingestion/test_ingester.py` `_fake_embed_resp` lines 250-256, `class TestEmbedAndStore` line 277 (checked in Step 3) | itself | Verified |
| `scripts/rag/llm_client.py` | Modify the module function `get_embedding` to decode with the helper and take the vector from the normalizer, keeping its `ValueError` messages. | It reads `parse_http_json(resp).get("embedding")`. | REQ-004; AC-5 | `scripts/rag/llm_client.py` `get_embedding` line 273, `embedding = parse_http_json(resp).get("embedding")` line 292 (checked in Step 3) | `tests/rag/test_llm_client_timeout.py` | Verified |
| `tests/rag/test_llm_client_timeout.py` | Modify to add the list-shape success case and a rejected-shape case for `get_embedding`. | `_EMBED_BODY` and the length and element cases use only the object shape. | REQ-004; AC-5 | `tests/rag/test_llm_client_timeout.py` `_EMBED_BODY` line 75, `_make_fake_client` line 78 (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/embedding_client.py` | Modify `_fetch_embedding` to decode with the helper and take the vector from the normalizer, keeping its `INVALID_RESPONSE` classification. | It reads `data.get("embedding")` from a dict-only parse. | REQ-005; AC-6 | `scripts/agent/memory/embedding_client.py` `_fetch_embedding` line 56, `data.get("embedding")` line 66, `except ValueError` line 101 (checked in Step 3) | `tests/agent/memory/test_embedding_client.py` | Verified |
| `tests/agent/memory/test_embedding_client.py` | Modify to add the list-shape success case and rejected-shape cases; leave the two cases that stub only `.json` unchanged. | Every success fixture is the object shape; two cases (lines 164 and 183) set only `mock_resp.json.return_value` and reach `invalid_response` through the decode failure. | REQ-005; AC-6 | `tests/agent/memory/test_embedding_client.py` lines 144, 164, 183 (checked in Step 3) | itself | Verified |
| `tools/run_embed_workers_benchmark.py` | Modify `probe_endpoint` to take the vector from the normalizer instead of `payload.get("embedding")`, keeping its named abort reasons. | The probe applies the object-only check and aborted against the live host. | REQ-006; AC-7 | `tools/run_embed_workers_benchmark.py` `probe_endpoint` line 185, `payload.get("embedding") if isinstance(payload, dict)` line 208 (checked in Step 3) | `tests/tools/test_run_embed_workers_benchmark.py` | Verified |
| `tests/tools/test_run_embed_workers_benchmark.py` | Modify to add a probe-passes case for the list shape; the existing malformed-payload case stays. | `_embed_ok` returns only the object shape. | REQ-006; AC-7 | `tests/tools/test_run_embed_workers_benchmark.py` `_embed_ok` line 44, `test_probe_aborts_on_a_malformed_response_payload` line 89 (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify the `Response:` sentence of the embedding request contract to state both accepted shapes and that other shapes fail. | The sentence states only the object shape. | REQ-007; AC-8 | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` line 98 (`Response: {"embedding": [float, ...]}`) (checked in Step 3) | N/A: documentation row | Verified |
| `docs/40_shared/shared_01_overview.md` | Modify the embedding vector contract paragraph to name the shape normalizer as part of `shared/vector_validation.py`. | The paragraph lists the element rules and does not mention response-shape handling. | REQ-007; AC-8 | `docs/40_shared/shared_01_overview.md` line 89 (checked in Step 3) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/llm_client.py` | `EMBEDDING_PATH` and `build_embed_url` own the request path; they stay unchanged. | REQ-003, REQ-004, REQ-005 |
| `scripts/rag/stages/search.py` | The one production caller of the RAG `get_embedding`; its call signature does not change. | REQ-004 |
| `scripts/rag/ingestion/ingester.py` | Builds `EmbeddingService` and owns the worker count; unchanged. | REQ-003 |
| `scripts/agent/factory.py` | Builds `EmbeddingClient`; unchanged. | REQ-005 |
| `.importlinter` | `shared` is a leaf layer (external imports only); the new functions import nothing from `agent`, `rag`, `db`, or `mcp_servers`. | REQ-001, REQ-002 |
| `tests/rag/test_rag_stages.py` | One test builds an embed response body with the object shape (line 404); it must keep passing. | REQ-004 |
| `tests/rag/test_stage_observability.py` | Builds the object-shape response (line 50); must keep passing. | REQ-003, REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The decode helper returns the decoded value for an object body, a list body, and a scalar body, and raises `ValueError` for invalid JSON and for content that is not bytes; `parse_http_json` is unchanged.
- `AC-2` (`REQ-002`): The normalizer returns the flat vector for `{"embedding": [v1, ..., vN]}`, `{"embedding": [[v1, ..., vN]]}`, `[{"embedding": [v1, ..., vN]}]`, and `[{"index": 0, "embedding": [[v1, ..., vN]]}]`.
- `AC-3` (`REQ-002`): The normalizer returns `None` for an empty list, a list with several objects, a nested `embedding` with several inner vectors, a missing key, a non-list `embedding`, an empty vector, and a scalar or string payload.
- `AC-4` (`REQ-003`): The ingestion embedder returns the vector for both accepted shapes, and an unrecognized shape ends as the existing embedding failure after the configured retries.
- `AC-5` (`REQ-004`): `get_embedding` of the RAG client returns the vector for both accepted shapes and raises `ValueError` for an unrecognized shape, a wrong length, and a non-numeric element, with the existing messages.
- `AC-6` (`REQ-005`): The memory embedding client returns a successful `EmbeddingResult` for both accepted shapes, and an undecodable body, an unrecognized shape, a wrong length, and a bad element each stay `invalid_response`; the two existing cases that stub only `.json` still end `invalid_response`.
- `AC-7` (`REQ-006`): The probe passes for both accepted shapes and still aborts with a named reason for connect failure, HTTP 501, non-JSON, and an unrecognized shape.
- `AC-8` (`REQ-007`): The two documentation statements name both accepted shapes, the shape the current endpoint returns, and that anything else fails; `uv run python tools/run_validation_gates.py` passes.
- `AC-9` (`REQ-008`): The full suite passes, diff coverage of the changed `scripts/` lines is at least 90 percent, and the probe of `tools/run_embed_workers_benchmark.py` passes against the live host through a minimal smoke run (`--workers 1 --corpus-size 2` with a scratch `--record` path), recorded in this Plan's Execution Status notes; the Phase 2 benchmark of the `embed_workers` Plan is not run here.
- No consumer keeps an object-only read of the embed response (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`): `rg 'get\("embedding"\)' scripts tools` lists none outside the normalizer.

## Tests
- Unit tests for the decode helper and the normalizer (`REQ-001`, `REQ-002`), including every rejected shape.
- For each of the four consumers, a case where the HTTP double returns the list shape and the consumer succeeds, and a case for an unrecognized shape that keeps the current failure classification (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`).
- Regression: every existing object-shape test of these modules stays green without edits to its expectations, including `tests/rag/test_rag_stages.py` and `tests/rag/test_stage_observability.py` (`REQ-003`, `REQ-004`).
- Tests use `MagicMock`, `AsyncMock`, or `httpx.MockTransport` doubles and never call the live host. The live probe is a manual verification (`REQ-008`).

## Documentation Impact
- Documentation must be updated (`REQ-007`). The task-scope row "Embedding vector validation contract (response boundary, stored vectors)" of `docs/00_index.md` names `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (the response contract sentence) and `docs/40_shared/shared_01_overview.md` (the `vector_validation.py` paragraph); both are target rows. `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` is the third document of that row and describes the stored-vector scan, which does not change.

## Assumptions
- The shape returned on 2026-12-21 is stable enough to design for, and accepting both shapes protects the system if the host later returns the documented object shape again.
- The request body `{"content": ...}` and the path `/embedding` stay as they are; the host answered 200 to that request on 2026-12-21.
- The configured embedding dimension of 1024 stays; the existing length check after the parse remains the only dimension rule.
- Overlap judged compatible (Step 8b): the Plan with id `dbrev006` also edits `docs/40_shared/shared_01_overview.md`, to name `shared/episodic_values.py` as a second contract home beside the `vector_validation.py` note. This Plan only extends the `vector_validation.py` sentence with the shape normalizer, so the two edits state different facts; whichever lands second re-reads the paragraph before editing it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner prefers to change the embed server output instead of the consumers. | No owner statement; the Issue assumes the consumers. | The owner states it on review. The change stays correct either way because the documented object shape remains accepted, so it does not decide which file a row changes. | False |
| UNK-02 | Whether the list shape is new (a server build change) or was always returned with a different option. | No earlier recorded response body exists in the repository. | The operator reads the server build and start options; no code in this Plan depends on the answer. | False |
| UNK-03 | Whether other configured embed hosts return the same shape. | Only the host on port 8081 was probed. | After implementation, run the benchmark tool probe against each configured embed URL (read-only POST); the helpers accept both shapes, so no row depends on it. | False |
| UNK-04 | Whether ingestion, memory, and RAG query embedding fail end to end against the live host as the code reading predicts. | The three consumers were read, not run against the host. | The live probe of Phase 8 runs through `EmbeddingService` unchanged and covers the ingestion path; memory and RAG paths are covered by their unit cases. | False |
| UNK-05 | Whether the list shape can carry more than one inner vector for one input under any server option. | No documented server option for it. | Rejected by design (`AC-3`); revisit only if a future host needs it. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/json_utils.py` | Modify | Low: one added function; `parse_http_json` and the 9 modules that import it unchanged | 1 | High (86% single author) | not applicable (rsynced) |
| `tests/shared/test_json_utils.py` | Modify | Low: test only | 1 | High (83% single author) | not applicable (rsynced) |
| `scripts/shared/vector_validation.py` | Modify | Low: one added function; imported by 7 modules, none changes behavior | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_vector_validation.py` | Modify | Low: test only | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/embedding.py` | Modify | Medium: the ingestion embedding path of every chunk | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/llm_client.py` | Modify | Medium: RAG query embedding | 3 | High (91% single author) | not applicable (rsynced) |
| `tests/rag/test_llm_client_timeout.py` | Modify | Low: test only | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/embedding_client.py` | Modify | Medium: memory write and retrieval vectors | 2 | High (96% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_embedding_client.py` | Modify | Low: test only | 1 | High (100% single author) | not applicable (rsynced) |
| `tools/run_embed_workers_benchmark.py` | Modify | Low: tool probe only | 1 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_run_embed_workers_benchmark.py` | Modify | Low: test only | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: documentation | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_01_overview.md` | Modify | Low: documentation | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (14 rows). `lint-imports` shows 10 contracts kept; `shared` is the leaf layer (`.importlinter`: `shared → (external only)`), and the two new functions import only `orjson` and the standard library, so no new edge is created (checked in Step 5).
- Owner decision D1: the shape normalizer lives in `scripts/shared/vector_validation.py`, the module that already calls itself the one embedding vector contract and that three of the four readers already import (`rag/ingestion/embedding.py`, `rag/llm_client.py`, `agent/memory/embedding_client.py`). It follows the module's style: it returns `None` instead of raising, so each caller keeps its own exception type and message. Alternative rejected: `scripts/shared/llm_client.py`, which owns the request path constants but is the chat client module (SSE streaming and hot-config handlers), not a vector or response contract. Alternative rejected: a new module, which adds a module for two small functions.
- Owner decision D2: the decode helper is a new sibling of `parse_http_json` in `scripts/shared/json_utils.py`. `parse_http_json` keeps its dict-only contract for its other users (`shared/http_transport.py`, `rag/llm_client.py` chat paths, `agent/history.py`, MCP services). Alternative rejected: relaxing `parse_http_json` to any JSON value, which changes a contract that 9 importing modules rely on. Alternative rejected: each consumer calls `orjson.loads` itself, which repeats the decode drift the helper's docstring was written to prevent.
- Accepted-shape rule (D3): unwrap a list that holds exactly one object, then read that object's `embedding`; if its first element is a list the vector must be that single inner list (outer length 1), otherwise the list is the flat vector; an empty vector or any other shape returns `None`. Element and length checks stay in `first_element_violation`, so a nested vector that is passed through unflattened would still fail there.
- Dependency graph: the four readers are the only code that reads the embed response key (`rg` over `scripts` and `tools`); `get_embedding` of the RAG client has one production caller (`scripts/rag/stages/search.py` line 87), `EmbeddingService.get_embedding` is called by `embed_and_store` and by the benchmark tool, and `EmbeddingClient` is built in `scripts/agent/factory.py` (checked in Step 5).
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed scripts/shared/vector_validation.py`): the seed's recorded tests are `tests/shared/test_vector_validation.py`, `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/rag/ingestion/test_rag_ingestion_pipeline.py`, `tests/rag/test_llm_client_timeout.py`, `tests/rag/test_rag_repository.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_utils.py`, and `tests/rag/test_stage_observability.py`. Nothing is removed or renamed and the object shape is still accepted, so the tests other than the four target test files are `not affected: additive change, the existing object-shape fixtures still pass` (checked in Step 3).
- Predictable fallout: all target scripts are far below the 32768 B module gate (largest `tools/run_embed_workers_benchmark.py` at 14335 B); no covered instruction file, pinned count, tool inventory, or generated block changes (`rg` of `docs` for generated tables naming `parse_http_json` or `first_element_violation` found none) (checked in Step 3).
- Historical churn (30 days): `scripts/rag/ingestion/embedding.py` 6, `scripts/rag/llm_client.py` 3, `scripts/agent/memory/embedding_client.py` 2, the other targets 1 each. The ingestion embedder is the high-churn file, so its row is a minimal edit of the one read site.
- Operational dependencies: no database, lock, or port is touched; no dependency is upgraded, so `pip-audit` is not applicable (checked in Step 5).
- Compatibility: the helpers add behavior and remove none; a host that still returns the documented object shape behaves as before.
- diff-cover baseline: the tree is clean against `master`, so `diff-cover` reports `No lines with coverage information in this diff` (exit 0). Current coverage of the target scripts from the filtered full run (20236 passed, 1 skipped): `scripts/shared/json_utils.py` 100%, `scripts/shared/vector_validation.py` 100%, `scripts/rag/ingestion/embedding.py` 95%, `scripts/agent/memory/embedding_client.py` 93%, `scripts/rag/llm_client.py` 84%. The 90% threshold of `rules/toolchain.md` section 7 applies to the changed lines at implementation.

## Implementation steps
1. **Phase 1: Decode helper**
   - [ ] Add the decode helper that returns any JSON value and raises `ValueError` for an undecodable body (`REQ-001`; `scripts/shared/json_utils.py`).
   - [ ] Add its unit cases (`REQ-001`; `tests/shared/test_json_utils.py`).
2. **Phase 2: Shape normalizer**
   - [ ] Add the normalizer and export it (`REQ-002`; `scripts/shared/vector_validation.py`).
   - [ ] Add the cases for both accepted shapes and every rejected shape (`REQ-002`; `tests/shared/test_vector_validation.py`).
3. **Phase 3: Ingestion embedder**
   - [ ] Update `EmbeddingService.get_embedding` to take the vector from the helpers (`REQ-003`; `scripts/rag/ingestion/embedding.py`).
   - [ ] Add the list-shape and rejected-shape test cases (`REQ-003`; `tests/rag/ingestion/test_ingester.py`).
4. **Phase 4: RAG query embedder**
   - [ ] Update `get_embedding` to take the vector from the helpers (`REQ-004`; `scripts/rag/llm_client.py`).
   - [ ] Add the list-shape and rejected-shape test cases (`REQ-004`; `tests/rag/test_llm_client_timeout.py`).
5. **Phase 5: Memory embedding client**
   - [ ] Update `_fetch_embedding` to take the vector from the helpers (`REQ-005`; `scripts/agent/memory/embedding_client.py`).
   - [ ] Add the list-shape and rejected-shape test cases (`REQ-005`; `tests/agent/memory/test_embedding_client.py`).
6. **Phase 6: Benchmark probe**
   - [ ] Update `probe_endpoint` to take the vector from the normalizer (`REQ-006`; `tools/run_embed_workers_benchmark.py`).
   - [ ] Add the probe-passes case for the list shape (`REQ-006`; `tests/tools/test_run_embed_workers_benchmark.py`).
7. **Phase 7: Documentation**
   - [ ] State both accepted shapes in the response contract (`REQ-007`; `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`).
   - [ ] Name the normalizer in the vector contract paragraph (`REQ-007`; `docs/40_shared/shared_01_overview.md`).
8. **Phase 8: Verification and deployment**
   - [ ] Run `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` and `uv run lint-imports` (`REQ-008`; `scripts/rag/ingestion/embedding.py`).
   - [ ] Run `uv run python tools/run_embed_workers_benchmark.py --workers 1 --corpus-size 2 --record <scratch path outside /opt/llm and not the default record path>` once against the live host and confirm the probe passes; the tool has no probe-only option, so this smoke run is the smallest load, its record is not the Phase 2 record, and the benchmark itself is not part of this Plan (`REQ-008`; `tools/run_embed_workers_benchmark.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-003`, `REQ-004`, `REQ-005`; `scripts/agent/memory/embedding_client.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/json_utils.py` | Unit | `uv run pytest tests/shared/test_json_utils.py` | The new decode cases pass; the `parse_http_json` cases are unchanged. |
| `scripts/shared/vector_validation.py` | Unit | `uv run pytest tests/shared/test_vector_validation.py` | Both accepted shapes return the flat vector; every rejected shape returns `None`. |
| `scripts/rag/ingestion/embedding.py` | Unit | `uv run pytest tests/rag/ingestion/test_ingester.py` | List-shape success and rejected-shape failure cases pass; existing cases pass. |
| `scripts/rag/llm_client.py` | Unit | `uv run pytest tests/rag/test_llm_client_timeout.py tests/rag/test_rag_stages.py tests/rag/test_stage_observability.py` | List-shape and rejected-shape cases pass; object-shape regressions pass. |
| `scripts/agent/memory/embedding_client.py` | Unit | `uv run pytest tests/agent/memory/test_embedding_client.py` | List-shape success and `invalid_response` cases pass, including the two `.json`-only cases. |
| `tools/run_embed_workers_benchmark.py` | Unit | `uv run pytest tests/tools/test_run_embed_workers_benchmark.py` | The probe passes for the list shape and aborts with a named reason otherwise. |
| The two documentation statements | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs checkers pass. |
| Changed `scripts/` and `tools/` files | Lint, type, architecture | `uv run ruff check`, `uv run mypy`, `uv run lint-imports` | No finding; 10 contracts kept. |
| Whole Plan | Full suite and coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | The suite passes and diff coverage of the changed `scripts/` lines is at least 90%. |
| Live endpoint | Manual smoke run | `uv run python tools/run_embed_workers_benchmark.py --workers 1 --corpus-size 2 --record <scratch path>` | The probe passes (the endpoint answers the list shape and the tool accepts it); record the outcome; the scratch record is not the Phase 2 record. |

## Risks
- **Risk**: Accepting a nested shape could hide a malformed reply, such as a server option that returns one vector per token → **Mitigation**: the normalizer accepts only an outer length of 1 and returns `None` otherwise, pinned by the rejected-shape cases (`AC-3`); the length and element checks still follow.
- **Risk**: Medium likelihood: `scripts/rag/ingestion/embedding.py` changed 6 times in 30 days, so the edit may conflict with other ingestion work → **Mitigation**: a one-site edit, its own phase and commit, and the targeted ingestion tests before the full suite.
- **Risk**: Two memory client tests stub only `.json`, not `.content`, and reach `invalid_response` through the decode failure; a decode helper that raises a different exception type would change that classification → **Mitigation**: the helper wraps the decoder error in `ValueError` as `parse_http_json` does, and `AC-6` pins those two cases.
- **Risk**: The production hosts keep failing until the change is deployed → **Mitigation**: Phase 8 hands off to `skills/deploy/SKILL.md` after the commit and push; deploying is the user's decision.
- **Risk**: The `embed_workers` benchmark Plan stays blocked if this Plan slips → **Mitigation**: this Plan is the first in the order recorded in Scope; the probe row (`REQ-006`) is independent of the three consumer rows, so it can land first if needed.
- **Risk**: The shared leaf layer gains a function that a future caller misuses for another endpoint → **Mitigation**: the normalizer's name and docstring state that it applies to the embed endpoint response only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Decode helper | Completed | — | 20261221-173737 |  |
| 2 | Phase 2: Shape normalizer | Completed | — | 20261221-173737 |  |
| 3 | Phase 3: Ingestion embedder | Completed | — | 20261221-173737 |  |
| 4 | Phase 4: RAG query embedder | Completed | — | 20261221-173737 |  |
| 5 | Phase 5: Memory embedding client | Completed | — | 20261221-173737 |  |
| 6 | Phase 6: Benchmark probe | Completed | — | 20261221-173737 |  |
| 7 | Phase 7: Documentation | Completed | — | 20261221-173737 |  |
| 8 | Phase 8: Verification and deployment | Completed | — | 20261221-174834 | Full suite and diff-cover (100% of 33 changed lines) passed; live smoke run passed (workers=1, 2 chunks, embed_failed=0, list-shape reply, 2026-12-21). deploy.sh ran at 5b07c77d4 (DEPLOYED_REV); the agent and mcp_* binaries (11) were then rebuilt from 1397a71fb (NUTKA_PARALLEL=1, 475 s) and swapped into /opt/llm/bin with the previous set kept in /opt/llm/bin.prev; manage_binaries.py check lists none stale. No agent, MCP, or Event Bus process was running on this host, so no restart was performed; production memory and RAG query embedding use the new code from the next agent start (the MCP servers start with it). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-171701_01_scripts_shared_json_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-171701_03_scripts_shared_vector_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-171701_05_scripts_rag_ingestion_embedding.py.md | 3,8 | Procedure | Completed | — | — |
| implementations/20261221-171701_07_scripts_rag_llm_client.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261221-171701_09_scripts_agent_memory_embedding_client.py.md | 5,8 | Procedure | Completed | — | — |
| implementations/20261221-171701_11_tools_run_embed_workers_benchmark.py.md | 6,8 | Procedure | Completed | — | — |
| implementations/20261221-171701_13_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261221-171701_14_docs_40_shared_shared_01_overview.md.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-163752_embedresp001_embed-response-shape-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-170445
- **Evidence revision**: 1277849ecd95872c2e7c2c9dca98f9383542d264
- **Related target files**: `scripts/shared/json_utils.py`, `tests/shared/test_json_utils.py`, `scripts/shared/vector_validation.py`, `tests/shared/test_vector_validation.py`, `scripts/rag/ingestion/embedding.py`, `tests/rag/ingestion/test_ingester.py`, `scripts/rag/llm_client.py`, `tests/rag/test_llm_client_timeout.py`, `scripts/agent/memory/embedding_client.py`, `tests/agent/memory/test_embedding_client.py`, `tools/run_embed_workers_benchmark.py`, `tests/tools/test_run_embed_workers_benchmark.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/40_shared/shared_01_overview.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (one shared parser) and Background (`parse_http_json` rejects a non-dict body, `scripts/shared/json_utils.py` line 146) | `scripts/shared/json_utils.py` | 1 | AC-1 | `tests/shared/test_json_utils.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes (one shared parser) and Background (`parse_http_json` rejects a non-dict body, `scripts/shared/json_utils.py` line 146) | `tests/shared/test_json_utils.py` | 1 | AC-1 | `tests/shared/test_json_utils.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (add a single response parser) and Background (observed shape, 2026-12-21) | `scripts/shared/vector_validation.py` | 2 | AC-2, AC-3 | `tests/shared/test_vector_validation.py` | Explicit in issue |
| REQ-002 | Issue Required Changes (add a single response parser) and Background (observed shape, 2026-12-21) | `tests/shared/test_vector_validation.py` | 2 | AC-2, AC-3 | `tests/shared/test_vector_validation.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (replace the inline reads) and Background (`scripts/rag/ingestion/embedding.py` line 68) | `scripts/rag/ingestion/embedding.py` | 3, 8 | AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (replace the inline reads) and Background (`scripts/rag/ingestion/embedding.py` line 68) | `tests/rag/ingestion/test_ingester.py` | 3 | AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (replace the inline reads) and Background (`scripts/rag/llm_client.py` line 292) | `scripts/rag/llm_client.py` | 4 | AC-5 | `tests/rag/test_llm_client_timeout.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (replace the inline reads) and Background (`scripts/rag/llm_client.py` line 292) | `tests/rag/test_llm_client_timeout.py` | 4 | AC-5 | `tests/rag/test_llm_client_timeout.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (replace the inline reads) and Background (`scripts/agent/memory/embedding_client.py` line 66) | `scripts/agent/memory/embedding_client.py` | 5, 8 | AC-6 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-005 | Issue Required Changes (replace the inline reads) and Background (`scripts/agent/memory/embedding_client.py` line 66) | `tests/agent/memory/test_embedding_client.py` | 5 | AC-6 | `tests/agent/memory/test_embedding_client.py` | Explicit in issue |
| REQ-006 | Issue Required Changes (benchmark probe) and Background (probe abort, 2026-12-21) | `tools/run_embed_workers_benchmark.py` | 6, 8 | AC-7 | `tests/tools/test_run_embed_workers_benchmark.py` | Explicit in issue |
| REQ-006 | Issue Required Changes (benchmark probe) and Background (probe abort, 2026-12-21) | `tests/tools/test_run_embed_workers_benchmark.py` | 6 | AC-7 | `tests/tools/test_run_embed_workers_benchmark.py` | Explicit in issue |
| REQ-007 | Issue Documentation Impact (response contract in the ingestion documentation) | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 7 | AC-8 | `uv run python tools/run_validation_gates.py` | Explicit in issue |
| REQ-007 | Issue Documentation Impact (response contract in the ingestion documentation) | `docs/40_shared/shared_01_overview.md` | 7 | AC-8 | `uv run python tools/run_validation_gates.py` | Explicit in issue |
| REQ-008 | Issue Acceptance Criteria and Testing Expectations (gates, diff coverage, manual live probe) | N/A: verification only, no file row | 8 | AC-9 | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`; manual smoke run of `tools/run_embed_workers_benchmark.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-171701 -->
