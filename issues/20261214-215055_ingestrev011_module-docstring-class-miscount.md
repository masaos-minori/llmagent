# The ingester module docstring counts seven classes but lists six, and two module docstrings name concerns the code does not own

## Priority
Low

## Summary
`scripts/rag/ingestion/ingester.py` is the entry point a reviewer reads first, and its module docstring
states "Thin orchestrator delegating to 7 concern-specific classes" while listing six names: the
seventh class the file constructs, `DocumentManager`, is missing from the list. Two further module
docstrings in the same package describe ownership the code does not exercise: `ChunkFactory` is
presented as "chunk creation logic" although chunk creation lives in `chunk_splitter.py`, and
`document_manager.py` carries a one-line docstring that names no concern and breaks the style every
sibling module uses. Correct the claims so the package's docstrings are a reliable map.

## Background
`scripts/rag/ingestion/ingester.py:3-9`:

```
Thin orchestrator delegating to 7 concern-specific classes:
   FileRouter, EmbeddingService, ChunkFactory, DocumentStore,
   TransactionManager, ChunkGroupingStrategy

Pipeline position: crawler -> chunk_splitter -> ingester
```

Verified 2026-12-14 against the construction sites in the same file:

- `EmbeddingService` - `ingester.py:180`
- `ChunkGroupingStrategy` - `:183`
- `FileRouter` - `:184`
- `DocumentManager` - `:263` (inside `ingest_all`, per run)
- `DocumentStore` - `:264`
- `ChunkFactory` - `:403` (per URL group)
- `TransactionManager` - `:498` (inside `commit_url_group`)

Seven classes are constructed; the docstring enumerates six. The omitted class is the one whose
responsibilities are contested in
`issues/20261214-215047_ingestrev003_freshness-query-duplication.md`, so the missing name is also the
class a reader is most likely to need a map for.

`scripts/rag/ingestion/chunk_preparation.py:2-8`:

```
Isolate chunk creation logic from ingester.py into ChunkFactory class.

ChunkFactory owns the parallel embedding orchestration — it creates the executor,
dispatches work, and collects results.
```

`ChunkFactory` creates no chunk: its only public method is `prepare(doc_id, chunk_files)`
(`chunk_preparation.py:35-73`), which submits `self._embed_and_store` (`:75-81`, a pass-through to
`EmbeddingService.embed_and_store`, `scripts/rag/ingestion/embedding.py:84-86`) to a
`ThreadPoolExecutor` and sorts the results into `(prepared_chunks, prepared_paths,
failed_paths_with_reasons, embed_failed_count)`. Chunk creation - splitting a crawl artifact into
numbered chunk files, with manifest and pointer - is `scripts/rag/ingestion/chunk_splitter.py`
(`_write_chunk_files`, `:511`). The class's own docstring (`chunk_preparation.py:24`, "Prepare chunks
for insertion by embedding them in parallel") is accurate; the module docstring and the class name are
not, and the module docstring's second sentence contradicts `embedding.py:6-7`, which claims
`EmbeddingService` owns the worker count - the contradiction `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md`
tracks.

`scripts/rag/ingestion/document_manager.py:1-3`:

```
"""scripts/rag/ingestion/document_manager.py

Document management for RagIngester."""
```

- The file is the only module under `scripts/rag/ingestion/` without a `#!/usr/bin/env python3`
  shebang: the other ingestion modules (`ingester.py:1`, `embedding.py:1`, `chunk_preparation.py:1`,
  `file_routing.py:1`, `transaction_commit.py:1`, `chunk_grouping.py:1`, `document_persistence.py:1`,
  `etag_manager.py:1`, `pipeline_utils.py:1`, `chunk_splitter.py:1`) all start with one.
- Its docstring names no concern, while every sibling states the concern it isolated from
  `ingester.py` ("Isolate document CRUD operations from ingester.py into DocumentStore class",
  `document_persistence.py:4`; "Isolate atomic commit logic from ingester.py into TransactionManager
  class", `transaction_commit.py:4`; "Isolate URL-based chunk aggregation from ingester.py into
  ChunkGroupingStrategy class", `chunk_grouping.py:4`). "Document management" describes no boundary:
  `DocumentStore` is also document management, and `DocumentManager`'s actual methods are the
  freshness decision path plus consistency reporting (`document_manager.py:47-107`).
- Both files are grandfathered in `tools/check_docstrings_baseline.txt` under the `missing separator`
  kind (`:212`, `:216`), the same kind recorded for 14 other modules in the package (`:205-220`), so
  today nothing in CI distinguishes a corrected docstring from an uncorrected one for them.

## Problem
- The count and the list disagree in the one sentence that is supposed to tell a newcomer how the
  ingestion orchestrator is decomposed; a reader who follows the list will look for `DocumentManager`'s
  responsibilities in `DocumentStore` or `TransactionManager`, which is where the duplicated freshness
  reads of `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` became invisible.
- "chunk creation logic" in `chunk_preparation.py` points at the wrong stage. A reader searching for
  how chunk files are produced finds `ChunkFactory`, and finds only an executor loop; the actual
  writer, `chunk_splitter.py`, is not named by any docstring in the ingester-facing modules.
- `document_manager.py`'s docstring and missing shebang make the module look outside the package's
  conventions, which is how it reads today in a package whose modules are otherwise uniform.
- Stale ownership sentences let the ownership questions in
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md` be answered from the
  docstrings alone, in either direction, without reading code.

## Reason for Change
- This batch's other issues already rely on module docstrings as the record of intent:
  `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md` cites the class docstring for
  `ETagManager.update()`'s intended role, and
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md` cannot be decided without
  one authoritative ownership sentence. Docstrings that contradict the code make those decisions
  guesswork.
- The same correction pattern was filed on the query side as
  `issues/20261214-204014_piprev014_stale-docstring-claims.md`.

## Implementation Intent
- Make the `ingester.py` docstring's list match the constructed set exactly, or restate it as the
  classes the orchestrator owns for the whole run (`EmbeddingService`, `ChunkGroupingStrategy`,
  `FileRouter`, constructed in `__init__`, `:180-184`) plus the per-run and per-group collaborators
  (`DocumentManager`, `DocumentStore`, `TransactionManager`, `ChunkFactory`), naming which are built
  where. The number and the list must agree.
- Rewrite `chunk_preparation.py`'s module docstring to say what the class does - parallel embedding
  preparation of already-written chunk artifacts - and name `chunk_splitter.py` as the producer of the
  files it consumes.
- For `document_manager.py`: add the shebang the rest of the package uses, and replace "Document
  management for RagIngester." with the sibling pattern ("Isolate ... from ingester.py into
  DocumentManager class" plus the one concern it owns). Do not restate `DocumentManager`'s
  responsibilities here beyond naming the concern: the class docstring rewrite belongs to
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- Do not decide the worker-pool ownership question in this issue; once
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md` is decided, write the single
  ownership sentence in whichever module the decision names.
- If a docstring edit removes the `missing separator` violation for a baselined file, update
  `tools/check_docstrings_baseline.txt` in the same commit
  (`uv run python tools/check_docstrings.py --update-baseline`); a baseline entry whose violation is
  gone is reported as stale and fails the gate.

## Target Files or Areas
- `scripts/rag/ingestion/ingester.py` (module docstring)
- `scripts/rag/ingestion/chunk_preparation.py` (module docstring)
- `scripts/rag/ingestion/document_manager.py` (shebang, module docstring)
- `tools/check_docstrings_baseline.txt` (only if a grandfathered violation is fixed)
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

## Required Changes
- `ingester.py`'s docstring: the listed class names are the classes the file constructs, and the count
  matches the list.
- `chunk_preparation.py`: no sentence that attributes chunk creation to `ChunkFactory`.
- `document_manager.py`: shebang present, module docstring names its concern in the package's existing
  wording.
- Baseline updated in the same commit when a `missing separator` entry becomes stale.

## Constraints
- Docstring-only change: no class moves, no renames, no signature changes, no behavior change. In
  particular `ChunkFactory`'s name stays as it is unless the merge decision in
  `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` is taken, because renaming a
  class would touch `tests/rag/ingestion/test_ingester.py`, which constructs it eleven times
  (`:303-556`).
- The `Pipeline position: crawler -> chunk_splitter -> ingester` line (`ingester.py:8`) is correct and
  stays.
- `tools/check_docstrings.py` must stay green with a baseline that does not grow
  (`AGENTS.md` Global Rule 9, `rules/tool-gates.md`).
- Do not add a docstring claim that a test does not keep honest; every sentence written here must be
  checkable against a named call site.

## Acceptance Criteria
- `rg -n "concern-specific classes" -A 3 scripts/rag/ingestion/ingester.py` lists seven names, or names
  a subset it states it is naming.
- `rg -rn "chunk creation" scripts/rag/ingestion` returns nothing in `chunk_preparation.py`.
- `head -1 scripts/rag/ingestion/*.py` shows the same shebang for every module in the package.
- `uv run python tools/check_docstrings.py` reports no new violation and no stale entry.

## Testing Expectations
- No new test is required for docstring wording. Run `uv run pytest tests/rag/ingestion -q` to confirm
  nothing behavioral changed.
- If the baseline is updated, `uv run python tools/check_docstrings.py` must print a shrinking
  grandfathered count, and a mutation check must confirm the gate still fails when a corrected
  docstring is reverted.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: confirm its class inventory matches the
  corrected docstring, and that `DocumentManager` is described as a distinct concern.
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`: no change expected; verify the stage
  descriptions still agree after the wording fix.

## Out of Scope
- Renaming `ChunkFactory`, merging it with `EmbeddingService`, or deleting the `_embed_and_store`
  pass-through - tracked in `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`.
- `DocumentManager`'s class docstring and its duplicated freshness reads - tracked in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- The worker-pool ownership sentence - tracked in
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md`.
- `ETagManager.update()`'s documented intent - tracked in
  `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md`.
- The size gate itself, and the naming drift in `rules/tool-gates.md` and `rules/toolchain-extras.md`,
  which name `tools/check_n.py` and `tools/check_n_baseline.txt` although the repository ships
  `tools/check_module_size.py`, `tools/check_module_size_baseline.txt`, and
  `tools/check_module_size_tools_baseline.txt`. That mismatch is a governance-docs fix, not part of
  this review batch.

## Dependencies
- Should land after, or in the same change as,
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md`, so the ownership sentence is
  written once in its final form.
- `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` decides whether
  `chunk_preparation.py` survives as a file; if the merge is taken, this issue's wording change for
  that module is absorbed by it.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: is `DocumentManager` intended to be an orchestrator-level concern (and therefore belong in the
  docstring list), or an internal detail of `DocumentStore` and `TransactionManager` that the list
  deliberately omits? The list and the count disagree, so the intent cannot be read from the file.
- 不明: was `ChunkFactory` named during the original extraction from a monolithic `ingester.py` with
  the intent that chunk creation move into it, or is the name simply leftover from that split? No
  document states a planned responsibility shift for it.
- 不明: should `tools/check_docstrings.py` require a concern-naming module docstring (the "Isolate ...
  into ... class" pattern) instead of only a separator, so this class of drift fails a gate rather than
  a review?

## AI Implementation Instruction
Edit docstrings only, one file at a time, and after each edit re-read the call sites the new sentence
names to confirm it is true. Run `uv run python tools/check_docstrings.py` after the last edit; if it
reports a stale baseline entry, regenerate the baseline with `--update-baseline` in the same commit
rather than leaving the entry.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215055
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/document_manager.py`, `tools/check_docstrings_baseline.txt`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
