# Align the embedding response parser with the response shape the embed endpoint returns

## Priority
High

## Summary
The embed endpoint configured for ingestion, memory, and RAG query embedding now answers `POST /embedding` with a list of objects holding a nested vector, while every production consumer parses a single JSON object holding a flat vector. Make the consumers accept the response shape the endpoint actually returns, through one shared parsing owner, so embedding requests succeed again.

## Background
- On 2026-12-21 the configured embed host answered `POST /embedding` with HTTP 200 and the body shape `[{"index": 0, "embedding": [[<1024 floats>]]}]`: a top-level list with one object, and a vector nested one level deeper than a flat list. A longer input text produced the same shape, so the endpoint returns one pooled vector per request. The inner length is 1024, equal to `memory_embed_dim = 1024` in `config/agent.toml` (Operationally observed, 2026-12-21).
- The documented request/response contract is a single object: `Response: {"embedding": [float, ...]}` in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (Documentation only).
- Three production code paths read the response as an object and take the `embedding` key (Explicit in code):
  - `scripts/rag/ingestion/embedding.py` (`EmbeddingService.get_embedding`) reads `data.get("embedding")` after `parse_http_json`.
  - `scripts/agent/memory/embedding_client.py` (`_fetch_embedding`) does the same.
  - `scripts/rag/llm_client.py` (`get_embedding`) does the same.
- `parse_http_json` in `scripts/shared/json_utils.py` raises `ValueError` when the parsed body is not a dict (Explicit in code). A list body therefore fails before the `embedding` key is read.
- The benchmark tool `tools/run_embed_workers_benchmark.py` (`probe_endpoint`) applies the same object assumption, so its probe aborted with `probe response malformed: missing or empty 'embedding' field` when run on 2026-12-21 (Operationally observed). This is what stopped Phase 2 of `plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md`.
- An earlier blocker of that Plan (`POST /v1/embeddings` answering 501) was resolved on the host side; this shape mismatch was the next failure found.

## Problem
Against the current endpoint, the object-shaped parsers cannot read a valid response:
- Ingestion embedding fails every attempt, because the `ValueError` from `parse_http_json` is caught and retried, and the chunk ends as an embedding failure (Strongly implied by code; not run end to end against the live host).
- The memory embedding client classifies the response as `INVALID_RESPONSE`, so memory runs without vectors (Strongly implied by code).
- RAG query embedding raises `ValueError` (Strongly implied by code).
- The Phase 2 benchmark that must precede the owner-approved `embed_workers` value cannot run.

## Reason for Change
- Correctness and production reliability: embeddings are the basis of vector search in RAG and memory, and the current mismatch silently degrades or blocks them.
- It blocks a pending Plan (`embed_workers` finalization) whose unit cannot complete without a successful benchmark.
- The cause is not known to be a server change versus an option difference (see Unresolved Questions), so the fix must not depend on guessing which version of the endpoint will be deployed.

## Implementation Intent
- Give response parsing one owner in the shared layer, instead of three copies of the object assumption, and have the three consumers and the benchmark probe call it.
- The owner accepts every shape the endpoint is known to return: the documented object with a flat vector, and the list-of-objects shape with a nested pooled vector (one inner vector). It returns a flat vector of floats.
- Anything else (empty list, several inner vectors, non-numeric elements, missing key) stays a deterministic failure under each consumer's existing failure classification and retry semantics. Do not loosen the element and dimension checks that already follow the parse.
- Keep the request body, endpoint path composition, retry policy, and failure kinds unchanged.
- Preserve existing behavior for the object shape so no deployed host that still answers it is affected.

## Target Files or Areas
- `scripts/shared/json_utils.py` or a shared embedding helper next to `scripts/shared/llm_client.py` (the owner; location is a design decision for the Plan)
- `scripts/rag/ingestion/embedding.py`
- `scripts/agent/memory/embedding_client.py`
- `scripts/rag/llm_client.py`
- `tools/run_embed_workers_benchmark.py`
- `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/test_llm_client_timeout.py`, `tests/agent/memory/test_embedding_client.py`, `tests/tools/test_run_embed_workers_benchmark.py` (fixtures return the object shape today)
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (response contract)

## Required Changes
- Add a single response parser for the embed endpoint that returns a flat vector from both known shapes, and raises `ValueError` with a named reason for any other shape.
- Replace the three consumers' inline `data.get("embedding")` reads and the benchmark probe's check with that parser.
- Add unit tests for the parser: object with a flat vector, list with one object and one nested vector, and the rejected shapes.
- Extend each consumer's tests with a case where the HTTP double returns the list shape and the consumer succeeds, and with a case for a rejected shape that keeps the current failure classification.
- Update the response contract sentence in the ingestion documentation.

## Constraints
- Do not change the request (`{"content": ...}`), `EMBEDDING_PATH`, `build_embed_url`, `embed_retry`, or `embed_workers` semantics.
- Do not weaken `first_element_violation` or the length check performed after the parse.
- No server-side change and no deployment of the embed host is part of this issue.
- Tests must not call the live host; use `respx` or `httpx` doubles. Any live check is manual.

## Acceptance Criteria
- A response body `[{"index": 0, "embedding": [[v1, ..., vN]]}]` yields the flat vector `[v1, ..., vN]` in the ingestion embedder, the memory embedding client, the RAG query embedder, and the benchmark probe.
- A response body `{"embedding": [v1, ..., vN]}` continues to yield the same flat vector.
- An empty list, a list with several objects or several inner vectors, a missing `embedding` key, and a non-numeric element each fail with the consumer's existing failure result and are not accepted.
- No consumer keeps its own object-only read of the response.
- With the host reachable, `uv run python tools/run_embed_workers_benchmark.py` passes its probe (manual check).
- `uv run python tools/run_validation_gates.py` passes and diff coverage of the changed `scripts/` and `tools/` lines is at least 90 percent.

## Testing Expectations
- Unit tests for the parser and for each of the four consumers, using HTTP doubles for both shapes and for the rejected shapes.
- Regression: the existing embedding tests for the object shape stay green without edits to their expectations.
- `uv run mypy`, `uv run ruff check`, and `uv run lint-imports` on the changed files.
- Manual: one live probe through `tools/run_embed_workers_benchmark.py` after the change, recorded in the Plan's Execution Status notes.

## Documentation Impact
Documentation must be updated. `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` states the response contract as a single object; it must state both accepted shapes and which one the current endpoint returns, as a boundary and failure-behavior note, without copying code.

## Out of Scope
- Running the Phase 2 benchmark itself, choosing or writing the `embed_workers` value, and the three procedures that depend on it.
- Restarting, reconfiguring, or upgrading the embed server, and changing its pooling or output options.
- Changing the embedding dimension, the model, or the stored vector format.
- Batch embedding requests (several inputs per call).

## Dependencies
- Blocks: Phase 2 of `plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md`, and its procedures `implementations/20261220-135214_04_config_ingester.toml.md`, `implementations/20261220-135214_05_scripts_rag_ingestion_ingester.py.md`, and `implementations/20261220-135214_06_docs_21_rag_rag_05_01-configuration-reference.md.md` (order: this issue first, then the live benchmark, then those procedures).
- No overlapping open issue or Plan was found for the response shape (checked with `view_workitem.py list --dir all --since 20261101 --grep`).

## Unresolved Questions
- Which side should change: the consumers (this issue's direction) or the embed server's output options? 不明. The owner decides; this issue assumes the consumers, because the server shape is observed and the dict-only assumption is spread over three copies.
- Whether the shape is new (a server build change) or was always returned by this host with a different option: 不明. No earlier probe of the response body exists in the repository.
- Whether other embed hosts (for example the agent-llm host on port 8080) return the same shape: 不明. Only the host on port 8081 was probed.
- Whether ingestion fails end to end against the live host as the code reading predicts: not run (Needs confirmation); the live check belongs to the verification of this issue.
- Whether the list shape can carry more than one inner vector for a single input under any server option: 不明. This issue rejects that case.

## AI Implementation Instruction
- Keep the change minimal: one shared parser, the four call sites, tests, and the one documentation sentence.
- Do not touch the request path, retry, dimension, or element checks, and do not start the benchmark or write `embed_workers`.
- Do not call the live host from tests. Do not print vector contents in logs or reports; quote only the shape.
- Stop and report if a consumer's failure classification would have to change, or if a fourth consumer of the response is found.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261219-162036_embedw001_benchmark-embedding-worker-count.md
- **Source implementation procedure**: implementations/20261220-135214_04_config_ingester.toml.md
- **Generated at**: 20261221-163752
- **Related target files**: `scripts/shared/json_utils.py`, `scripts/rag/ingestion/embedding.py`, `scripts/agent/memory/embedding_client.py`, `scripts/rag/llm_client.py`, `tools/run_embed_workers_benchmark.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
