# Read each chunk artifact once: grouping, group re-check, and embedding re-validate the same file

## Priority
High

## Summary
One chunk JSON file is parsed and fully validated three or more times per ingestion run, and
the parsed `ChunkDocument` produced by the grouping stage is thrown away. Restructure the
ingestion path so that each file is read and validated once and the validated document is
carried forward to the group check, the embedding step, and the failure sidecar.

## Background
`scripts/rag/ingestion/pipeline_utils.py:240-313` (`read_chunk_json`) is the single strict
reader: exact key-set check, envelope validation, and per-field validation. It is the only
reader of chunk artifacts in the ingestion path, and four call sites use it per run:

- `scripts/rag/ingestion/chunk_grouping.py:82` — `ChunkGroupingStrategy.group()` reads every
  file to build its `ChunkGeneration` key, then keeps only the `Path` in the group
  (`chunk_grouping.py:111`); the parsed `ChunkDocument` is discarded.
- `scripts/rag/ingestion/ingester.py:329-362` — `RagIngester.ingest_url_group()` re-reads
  every file of the group (`N+1` reads: `:330` for the first file, then the loop at `:339-341`
  re-reads all files including the first) and re-derives `ChunkGeneration` for each
  (`:337`, `:347`) to compare with `first_key`.
- `scripts/rag/ingestion/embedding.py:89` — `EmbeddingService.embed_and_store()` reads the
  same files again through `ChunkFactory.prepare` (`scripts/rag/ingestion/chunk_preparation.py:43-47`).
- `scripts/rag/ingestion/file_routing.py:278` — `FileRouter.write_error_metadata()` reads the
  file a third time for every file routed to `failed/`.

`RagIngester._read_chunk_json` (`scripts/rag/ingestion/ingester.py:467-469`) is a private
method whose body is only `return read_chunk_json(path)`, so the ingester hides the shared
reader behind a one-line alias. The query-side review batch recorded the same shape in two
other places: an unread stage output
(`issues/20261214-204001_piprev001_augment-stage-output-unread.md`) and an unconsumed
one-line API (`issues/20261214-204005_piprev005_unconsumed-repository-api.md`).

## Problem
For a group of `N` chunk files, one `ingest_all` run performs `3N + 1` full
read-and-validate passes (`N` in grouping, `N + 1` in `ingest_url_group`, `N` in
`EmbeddingService`), plus up to `N` more for the sidecar of each rejected file. The group
re-check cannot produce a different answer than grouping already produced: grouping keys the
dict by `ChunkGeneration` (`chunk_grouping.py:78,111`), so every file in a group has, by
construction, an identical key, and `ingester.py:348` (`if cf != first_key`) can only fail for
callers that build groups themselves (tests). The same invariant is also implemented twice:
chunk-index contiguity is enforced in `ingester.py:363-377` and again, for the artifact
writer, in `pipeline_utils.validate_generation` (`pipeline_utils.py:431-434`).

## Reason for Change
- Cost: JSON parse, envelope validation, and field validation run three times per file on the
  batch path that processes the whole `chunk/` directory.
- Drift risk: three call sites independently re-derive the same facts (url, lang, etag,
  chunk_index, generation id) from the same payload; a change to the strict reader's contract
  has to be mirrored in each of them.
- Ownership: the stage that already parsed the artifact is the one that discards it, so the
  downstream stages have no validated data to consume and re-parse instead.

## Implementation Intent
Choose one "parse once" shape and make it the pipeline contract:

- Option A (preferred shape to evaluate): `ChunkGroupingStrategy.group()` returns, per group,
  the `ChunkGeneration` key plus the validated `ChunkDocument`s (or a small
  `(Path, ChunkDocument)` pair list). `ingest_url_group`, `ChunkFactory`, and
  `EmbeddingService` consume the validated documents instead of re-reading paths, and
  `FileRouter` builds the sidecar from the document it was given.
- Option B (smaller step): keep the current signatures and add a per-run read cache inside the
  ingester (`path -> ChunkDocument`) that all four call sites share.
- Either way, delete the one-line alias `RagIngester._read_chunk_json` and call
  `pipeline_utils.read_chunk_json` directly.
- Keep exactly one production owner of the chunk-index contiguity rule on the ingestion side;
  state in the docstring which stage enforces it.

Decide the option before implementation; Option A changes four signatures, Option B changes one
module. `skills/plan-to-implementation-procedure` should produce one procedure per touched file.

## Target Files or Areas
- `scripts/rag/ingestion/ingester.py`
- `scripts/rag/ingestion/chunk_grouping.py`
- `scripts/rag/ingestion/embedding.py`
- `scripts/rag/ingestion/chunk_preparation.py`
- `scripts/rag/ingestion/file_routing.py`
- `scripts/rag/ingestion/pipeline_utils.py` (reference only for this issue)

## Required Changes
- Return the validated `ChunkDocument` from the grouping stage, or share one per-run parse
  cache, so that a chunk file is validated once per ingestion run.
- Remove the re-parse loop in `ingester.py:339-346` and the duplicated `ChunkGeneration`
  derivation at `:337,347` once the group data is carried forward.
- Delete `RagIngester._read_chunk_json` (`ingester.py:467-469`) and use
  `pipeline_utils.read_chunk_json` at the remaining call sites.
- Feed `FileRouter.write_error_metadata` (`file_routing.py:267-315`) from the validated
  document when one is available, keeping the unreadable-payload fallback.
- State in `ChunkGroupingStrategy.group` and `RagIngester.ingest_url_group` docstrings which
  stage validates chunk-index contiguity in the ingestion path.

## Constraints
- Per-file failure behavior must not change: `parse_failed` and `validation_failed` rejections
  still produce one `(path, reason)` entry, one per-file WARNING, and one `failed/` move with a
  `.error.json` sidecar (`file_routing.py:181-236`).
- `IngestionRunSummary` counter meanings (`ingester.py:539-585`) and `exit_code()` semantics
  must stay identical.
- The `.error.json` fallback for an unreadable payload must survive: a file that fails the
  strict reader has no `ChunkDocument` to pass along.
- Do not weaken `read_chunk_json`'s strictness (exact key set, envelope, `generation_id`) to
  make the reuse easier.
- Memory: holding validated documents for all active groups of a run is bounded by the
  `chunk/` directory contents; do not introduce a second long-lived copy.

## Acceptance Criteria
- A single `ingest_all` run validates each chunk file exactly once in the production path
  (verified by a counting test, see below).
- `RagIngester` no longer defines `_read_chunk_json`; no ingestion module re-implements
  `read_chunk_json`'s rules.
- The group-consistency decision in `ingest_url_group` either disappears (data carried
  forward) or is documented as the enforcement point with a stated reason why grouping alone
  is not enough.
- `uv run pytest tests/rag/ingestion -q` passes with no test deleted, and `uv run mypy` and
  `uv run ruff check` stay clean.

## Testing Expectations
- Add a regression test that counts `pipeline_utils.read_chunk_json` invocations for a
  two-file, one-URL group through `RagIngester.ingest_all` and asserts the file is validated
  once (patch the shared reader and delegate to the real implementation).
- Keep `tests/rag/ingestion/test_chunk_grouping.py`, `test_rag_ingestion_pipeline.py`,
  `test_generation_lifecycle.py`, `test_rag_ingester.py`, and
  `test_rag_ingester_callback.py` green; adapt their mocks to the new grouping return shape.
- Keep the existing rejection-path assertions (sidecar content, `failed/` destination,
  `rejected_files` entries).
- Run the ingestion boundary checks that already cover this area:
  `uv run pytest tests/rag/ingestion -q`, `uv run lint-imports`.

## Documentation Impact
Update only where the behavior contract is documented:
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the stage sequence and what each
  stage receives (validated document vs path).
- `docs/21_rag/rag_02_06_ingestion_pipeline-supporting-components.md`: `FileRouter` sidecar
  construction and the single validation point.
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: which stages call the strict reader.
Intent-level wording only; no line-number or symbol-level implementation detail beyond the
existing reference style of those files.

## Out of Scope
- `scripts/rag/ingestion/chunk_splitter.py` and the generation manifest/pointer lifecycle
  (`pipeline_utils.py:357-507`) — covered by the chunk-splitter review batch.
- `scripts/rag/ingestion/crawler.py`, `crawler_utils.py`, `http_fetcher.py`, `robots.py`,
  `link_discovery.py`, `content_extractor.py`, `language_resolver.py`, `crawl_persister.py` —
  covered by the crawler review batch.
- DB schema, `chunks`/`chunks_vec` insert shape, and `scripts/db/` modules.
- The query-side pipeline under `scripts/rag/` (piprev batch).
- Removing the contiguity rule itself; the issue only asks for one owner of it.

## Dependencies
- Related pattern, query side: `issues/20261214-204001_piprev001_augment-stage-output-unread.md`
  and `issues/20261214-204005_piprev005_unconsumed-repository-api.md`.
- Should land before `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`:
  several unreachable defensive re-checks exist only because each stage re-parses the payload.
- No dependency on `scripts/db/` or `scripts/mcp_servers/` changes.

## Unresolved Questions
- 不明: is a run-wide parse cache (Option B) acceptable, or must the validated document be an
  explicit part of the `ChunkGroupingStrategy` public return (Option A)?
- 不明: should `ingest_url_group` remain callable with paths built by a caller other than
  `ChunkGroupingStrategy` (its tests do so); if yes, the re-validation check must stay.
- 不明: which stage is the declared production owner of chunk-index contiguity — the ingester
  group check or the chunk splitter's generation validator — when both currently enforce it?

## AI Implementation Instruction
Do not change validation rules; change only who validates and how often. Preserve every
rejection path and counter. One shared validated `ChunkDocument` per file per run is the goal.
Do not touch `chunk_splitter.py`, the crawler modules, or `scripts/db/`. Keep
`read_chunk_json` as the single reader and delete the private alias in `ingester.py`.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) → `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215045
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/pipeline_utils.py`
