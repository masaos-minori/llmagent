# EmbeddingService stores a worker count it never uses and reports every embed failure as one reason

## Priority
Medium

## Summary
`EmbeddingService` accepts and stores `workers`, declares ownership of it in its module
docstring, and never reads it: the thread pool is built by `ChunkFactory`. The same value is
therefore passed to two collaborators, and the class's own default differs from the configured
value. Its `get_embedding` also collapses three different outcomes into one `None` sentinel, so
the pipeline cannot distinguish "no content to embed" from "embed endpoint unreachable".

## Background
The ingestion classes were extracted from `ingester.py` one concern at a time, each carrying its
module docstring about the concern it owns. `scripts/rag/ingestion/embedding.py:6-7` states:
"EmbeddingService owns the embed URL, retry count, worker count, and HTTP client — these are
configuration concerns, not orchestration concerns." The parallel execution, however, lives in
`ChunkFactory` (`scripts/rag/ingestion/chunk_preparation.py:23-33`), which builds
`ThreadPoolExecutor(max_workers=self._workers)` at `:43`. `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:57`
already describes the real owner: "Embedding runs in `embed_workers` threads per URL group
(`scripts/rag/ingestion/chunk_preparation.py`)."

Verified 2026-12-14:

- `scripts/rag/ingestion/embedding.py:40` assigns `self._workers = workers`; `self._workers`
  occurs nowhere else in the file.
- `scripts/rag/ingestion/ingester.py:180-182` passes `self._embed_workers` into
  `EmbeddingService`, and `scripts/rag/ingestion/ingester.py:403` passes the same value into
  `ChunkFactory`.
- `scripts/rag/ingestion/ingester.py:170` reads `int(cfg.get("embed_workers", 4))`, while
  `config/ingester.toml` sets `embed_workers = 1`.

## Problem
- A constructor parameter and an instance field that no code reads make the class's contract
  wider than its behavior, and its docstring claims ownership the class does not exercise.
  Whoever changes `embed_workers` will look at `EmbeddingService` first, because the class says
  it owns the value.
- Threading the same knob into two collaborators invites divergence: nothing keeps the two
  constructor arguments consistent, and one of them is inert.
- `get_embedding` (`scripts/rag/ingestion/embedding.py:43-82`) returns `None` for three
  different outcomes: empty or whitespace-only content (`:45-46`), and any failure after
  `retry_count` attempts (`:69-82`). `embed_and_store` (`:103-116`) turns every `None` into
  `IngestionFailureReason.EMBEDDING_FAILED`, which then drives `chunks_embed_failed`
  (`ingester.py:570`) and the `embed_failed` argument of the consistency check
  (`ingester.py:269-271`). A chunk whose content is whitespace-only is therefore reported as an
  embedding failure even though no request was attempted.
- The embed request contract is written twice: this class posts `json={"content": text}`
  (`embedding.py:49-52`) and the query side posts the same shape
  (`scripts/rag/llm_client.py:287-291`), with different validation depth after the response —
  the ingestion side calls `first_element_violation(embedding)` without a dimension
  (`embedding.py:61`, explained by the comment at `:58-60`), the query side passes the
  configured dimension (`rag/llm_client.py:296`).

## Reason for Change
- The unused field is a dead contract surface, the same class of defect already filed for the
  query side (`issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md`,
  `issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md`).
- The `None` sentinel makes the ingestion failure counters ambiguous: an operator reading
  `chunks_embed_failed` cannot tell an endpoint outage from malformed content, which is the
  distinction the `IngestionFailureReason` vocabulary exists to carry.
- The code default (4) and the configured value (1) disagree; the disagreement is invisible
  because the field is unused, so no test or run would notice either value.

## Implementation Intent
- Remove the `workers` parameter and field from `EmbeddingService`, or move the parallel
  execution into `EmbeddingService` and out of `ChunkFactory`. Choose one ownership; the class
  docstring must then match what the class actually owns. The existing documentation already
  describes `ChunkFactory` as the owner, so removal is the smaller change.
- Replace the `None` sentinel with the failure vocabulary the module already has: return a
  reason (`IngestionFailureReason`) or raise, so the caller distinguishes "no content",
  "endpoint failure", and "size/element rejection" (`embedding.py:119-132` already distinguishes
  the last one).
- Decide whether the empty/whitespace-content case belongs in the embedding service at all,
  given the strict reader already requires a non-empty `content`
  (`scripts/rag/ingestion/pipeline_utils.py:284`).
- Record the code-default question instead of silently changing a value: `embed_workers` and the
  `4` default are a configuration decision, not part of this issue's fix.

## Target Files or Areas
- `scripts/rag/ingestion/embedding.py`
- `scripts/rag/ingestion/chunk_preparation.py`
- `scripts/rag/ingestion/ingester.py`
- `tests/rag/ingestion/` (embedding and failure-reason coverage)
- `config/ingester.toml` (documentation of the key only; value changes are not requested here)

## Required Changes
- Delete the `workers` parameter and `self._workers` field from `EmbeddingService`, and correct
  the module docstring's ownership claim, unless the ownership move is chosen instead.
- Make `EmbeddingService` report why embedding did not happen, using
  `IngestionFailureReason`, instead of returning `None`.
- Keep the retry loop and backoff behavior (`embedding.py:47-81`) unchanged.
- State the shared embed request shape in one place, or reference the query-side implementation
  from the ingestion side, so the payload contract is not maintained twice.

## Constraints
- `embed_and_store`'s return type (`PreparedChunk | IngestionFailureReason`) is consumed by
  `chunk_preparation.py:52-61`; any new reason must remain a member of the existing
  `IngestionFailureReason` enum or be a documented non-enum reason like
  `embedding_partial_failure` (`scripts/rag/ingestion/file_routing.py:32-34`).
- `chunks_embed_failed`, `chunks_failed`, and the consistency-check `embed_failed` argument must
  keep their current meanings unless the reporting change is explicitly approved.
- Do not change `embed_retry`, `embed_workers`, or any `config/ingester.toml` value in this
  issue; the value question is open in
  `issues/20261214-204009_piprev009_sqlite-default-conflict.md`'s configuration-default discussion
  and must not be re-decided here.
- `tests/rag/ingestion/` currently patches the embed endpoint; keep that seam working.

## Acceptance Criteria
- `EmbeddingService` has no field that no method reads, and its module docstring lists only what
  it actually owns.
- No embed outcome reaches `failed/` as `EMBEDDING_FAILED` when no request was attempted, or a
  test proves that case is reported with a distinct reason.
- The `workers` value is supplied to exactly one collaborator.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, and `uv run mypy` are clean.

## Testing Expectations
- Add a test that a whitespace-only chunk content produces the documented reason, and that it is
  not counted as an endpoint failure.
- Add a test that a request failure after `embed_retry` attempts produces the endpoint-failure
  reason and is counted in `chunks_embed_failed`.
- Mutation check: removing the retry loop must fail an existing test.
- Keep `tests/rag/ingestion/test_rag_ingester.py` failure-routing assertions green.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: confirm the worker-count owner in the
  embedding section (the file already names `chunk_preparation.py`).
- `docs/21_rag/rag_05_04-error-handling-reference.md`: record the failure reasons the ingestion
  embedding step can produce, including the no-content case.
- `docs/21_rag/rag_05_01-configuration-reference.md`: note that `embed_workers` is read once, by
  the parallel-execution owner, and that the code default differs from the configured value until
  the value decision is made.

## Out of Scope
- The parallel-execution design (worker count, ordering of `as_completed`) beyond ownership.
- The embed endpoint's response contract and the query-side `get_embedding` implementation
  (`scripts/rag/llm_client.py`) — query-side review batch already covers that module.
- `shared/vector_validation` rules and the `floats_to_blob`/`validate_embedding_blob` chain.
- Changing any numeric config value.

## Dependencies
- Related open question: `issues/20261214-204009_piprev009_sqlite-default-conflict.md` (code
  defaults restating config values on the query side).
- Related grouping decision: `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`
  (the embedding duo `embedding.py` + `chunk_preparation.py` is a merge candidate once ownership
  is settled).
- No dependency on `scripts/db/` or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: is `embed_workers = 1` in `config/ingester.toml` an operational decision (single-worker
  embedding) or a placeholder, and is the code default `4` an approved fallback?
- 不明: should the ownership move (embedding parallelism inside `EmbeddingService`) be preferred
  over deleting the parameter, given the module docstring's stated intent?
- 不明: is a whitespace-only chunk a possible artifact of the chunk splitter, and if so should it
  be rejected earlier as a malformed artifact rather than reported during embedding?

## AI Implementation Instruction
Pick one ownership for `workers` and one failure vocabulary for embedding, then delete the inert
field. Do not change retry counts or config values. Keep failure routing and counters identical
unless the reason split is explicitly approved.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) → `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215049
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/ingester.py`, `config/ingester.toml`
