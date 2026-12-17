# No ingestion module is under 2 KB except the package marker; two pairs of small modules are worth merging and one pair is not

## Priority
Low

## Summary
Measured byte sizes show that, inside the ingester review batch's file allocation, the only module at
or under 2 KB is `scripts/rag/ingestion/__init__.py` (90 B), which must stay as the package marker. The
two real merge candidates are both larger than 2 KB but are each a single concern split across two
files with a one-way import and a pass-through method between them: `chunk_preparation.py` (3620 B)
into `embedding.py` (5261 B), and `document_persistence.py` (3347 B) into `document_manager.py` (6251
B). The pair that looks mergeable - `etag_manager.py` and `document_manager.py` - should not be merged.
This issue records the measurements, the candidates, the rejected candidates, and the ordering
dependency on the decisions that change these classes' ownership.

## Background
Measured 2026-12-14 with `wc -c scripts/rag/ingestion/*.py` (bytes):

| Module | Size | Batch allocation |
|---|---|---|
| `__init__.py` | 90 | this issue |
| `document_persistence.py` | 3347 | this issue |
| `chunk_preparation.py` | 3620 | this issue |
| `chunk_grouping.py` | 4317 | this issue |
| `embedding.py` | 5261 | this issue |
| `transaction_commit.py` | 5342 | this issue |
| `document_manager.py` | 6251 | this issue |
| `etag_manager.py` | 6756 | this issue |
| `pipeline_utils.py` | 18826 | shared: ingester half is `select_active_chunk_files` and `read_chunk_json`; chunk half is `ChunkJsonRaw`, `is_already_processed`, `collect_source_files`, `chunk_file_name`, `manifest_path`, `pointer_path`, `build_manifest`, `validate_generation`, `read_pointer`, `write_pointer`, `cleanup_other_generations`, `compute_chunk_generation_id`, `read_crawl_json` |
| `file_routing.py` | 11563 | this issue |
| `ingester.py` | 26670 | this issue |
| `content_extractor.py` | 1515 | crawler batch |
| `language_resolver.py` | 1102 | crawler batch |
| `link_discovery.py` | 2598 | crawler batch |
| `chunk_splitter.py`, `chunk_japanese.py`, `chunk_english.py`, `chunk_utils.py` | 29704, 8881, 4995, 6778 | chunk batch |

Gate and tooling facts:

- The repository's module-size gate is an upper bound only: `tools/check_module_size.py` fails a
  `scripts/**/*.py` module over 32768 B, with `tools/check_module_size_baseline.txt` grandfathering the
  modules already over it (`tools/TOOL_DESCRIPTIONS.md`, "Consistency checker" row for
  `check_module_size.py`; `rules/tool-gates.md`, "A `scripts/**/*.py` module was added, or an existing
  module grew"). No minimum module size exists, so nothing in CI encourages merging.
- `tools/split_module_nodes.py` exists to split oversize modules (`measure` and `extract`). There is no
  merge counterpart in `tools/`, so a merge is a manual move of definitions plus the import sites.
- The import-linter contracts in `.importlinter` are package-level (`rag must not import from agent or
  mcp_servers`, `:44-48`; `rag -> db, shared`, `:17`). Merging two modules inside `rag.ingestion`
  changes no contract, so `PYTHONPATH=scripts uv run lint-imports` stays green without edits.

## Candidate A: merge `chunk_preparation.py` into `embedding.py`
The two files are one concern separated by a single one-way import and a method that does nothing but
re-declare the other module's signature:

- `scripts/rag/ingestion/chunk_preparation.py:17` - `from rag.ingestion.embedding import
  EmbeddingService`. Nothing in `embedding.py` imports `chunk_preparation`.
- `scripts/rag/ingestion/chunk_preparation.py:75-81` - `ChunkFactory._embed_and_store(doc_id, path)`
  has one statement: `return self._embed_service.embed_and_store(doc_id, path)`, with a return
  annotation (`PreparedChunk | IngestionFailureReason`) that restates
  `scripts/rag/ingestion/embedding.py:84-86`. The executor submits this wrapper
  (`chunk_preparation.py:45-47`).
- Ownership is contested in exactly this pair: `embedding.py:6-7` claims `EmbeddingService` owns the
  worker count while `chunk_preparation.py:6-7` claims `ChunkFactory` owns the parallel embedding
  orchestration, and the pool is in fact built at `chunk_preparation.py:43` from
  `self._workers`, which `ingester.py:403` passes from `self._embed_workers`
  (`issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md`).
- The unreachable `else` branch and the always-true `hasattr` test that
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md` removes are the direct
  consequence of this indirection: the wrapper re-declares a union type, so the consumer re-tests it.

Blast radius measured 2026-12-14 (`rg -n "chunk_preparation" scripts tests`): 4 lines -
`scripts/rag/ingestion/ingester.py:30`, `tests/rag/ingestion/test_ingester.py:26`,
`tests/rag/ingestion/test_rag_ingester.py:14`, and the module's own docstring line. In `docs/`, the
module is named once (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`). Merged size would be
about 8.9 KB, well inside the 32768 B gate, so no baseline entry is created or changed.

## Candidate B: merge `document_persistence.py` into `document_manager.py`
- `scripts/rag/ingestion/document_persistence.py:14` imports `DocumentManager`, and
  `DocumentStore.__init__` (`:22-31`) takes it as a required collaborator. `DocumentManager` imports
  nothing from `document_persistence.py`: the dependency is one-way inside one concern (the `documents`
  table row lifecycle), and the only thing the import carries is a type that the caller always supplies
  anyway.
- `scripts/rag/ingestion/transaction_commit.py:18` and `scripts/rag/ingestion/ingester.py:32` are the
  only importers of `DocumentStore`; `ingester.py:263-264` builds `DocumentManager` and then passes it
  to `DocumentStore`, which is the construction order the default parameter already encodes.
- The two modules also hold the two halves of one duplicated query: `DocumentStore.get_or_create`
  (`document_persistence.py:36-81`) and `DocumentManager.handle_existing_document`
  (`document_manager.py:47-107`) each read the stored freshness columns, which
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` asks to unify - the shared read
  needs a single owning module, and this merge supplies one.
- Blast radius (`rg -n "document_persistence" scripts tests`): 7 lines, of which one is a test comment
  (`tests/rag/ingestion/test_ingestion_freshness.py:130`). In `docs/` the module is named once.
  Merged size would be about 9.6 KB.

## Rejected candidates
- `__init__.py` (90 B): the only module in this allocation at or under 2 KB. It is the package marker
  for `rag.ingestion`, and `-m rag.ingestion.ingester` (`deploy/setup_services.sh:296`),
  `rag.ingestion.<module>` test patch targets, and the docstring convention of naming the module path
  all depend on that package path existing as a package. Merging it away buys one file and costs the
  package identity.
- `etag_manager.py` (6756 B) into `document_manager.py` (6251 B): a 13 KB module combining the ETag
  decision surface with the document lifecycle would cross the boundary that
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` and
  `issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md` are trying to make clearer,
  and 13 KB is the largest module in this allocation after `pipeline_utils.py` and `ingester.py`. The
  fix for those files is a shared read in one owner, not a merged file.
- `chunk_grouping.py` (4317 B) into `transaction_commit.py` (5342 B): grouping is a pre-commit pure
  transformation and commit is the transaction boundary; `transaction_commit.py:6` explicitly states
  "File routing happens AFTER commit success, outside the transaction boundary". Merging a pre-commit
  concern into the transaction module erases the boundary the docstring exists to protect.
- `content_extractor.py` (1515 B) and `language_resolver.py` (1102 B): the only substantive pair at or
  under 2 KB anywhere in `scripts/rag/ingestion/`, but they are the crawler batch's allocation. Filing
  that merge here would create two issues for the same files; the crawler batch files it instead
  (its language whitelist duplication is also listed there: `crawler_utils.py:29,31` against
  `document_persistence.py:17`).
- `pipeline_utils.py`: merging it would move chunk-generation vocabulary (manifest, pointer,
  generation ids) that the chunk review batch is reviewing separately. Its ingester-side half is
  already cited by `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md` and
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md` as the validation owner, and the
  freshness issues in this batch (`issues/20261214-215046_ingestrev002_etagmanager-update-unreachable.md`,
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`) depend on it staying stable.

## Problem
- The batch's allocation has no 2 KB merge target, so the requested size sweep produces a negative
  result that has to be recorded, or the next review will re-measure the same files.
- Two module boundaries are not concern boundaries: in both candidates a private import and a
  pass-through method carry information that the type system already provides, and in candidate A that
  indirection is what forces the re-testing that
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md` has to remove.
- Module counts in this package grew during the extraction of `ingester.py` (every sibling docstring
  says "Isolate ... from ingester.py into ... class"), and nothing has re-tested whether the extracted
  pairs still need to be separate files now that `ingester.py` is a thin orchestrator.

## Reason for Change
- Fewer files where the split adds only indirection, while keeping the splits that encode a real
  boundary (transaction vs routing, grouping vs commit, ETag decisions vs document rows).
- `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` needs one owning module for the
  shared freshness read; candidate B is where that ownership can land without inventing a new module.
- `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md` becomes smaller if candidate A
  lands first: the union re-test disappears with the wrapper instead of being rewritten in place.

## Implementation Intent
- Candidate A first (Option A, recommended): move `ChunkFactory` into `scripts/rag/ingestion/embedding.py`,
  delete `_embed_and_store`, and submit `self._embed_service.embed_and_store` directly in the executor
  (`chunk_preparation.py:45-47` becomes `executor.submit(self._embed_service.embed_and_store, doc_id,
  path)`). Keep `ChunkFactory` a separate class in the same module: the merge is about the file, not
  about collapsing the classes. `import shutil`-style module-level imports stay module-level.
- Then Candidate B (Option B): move `DocumentStore` into `scripts/rag/ingestion/document_manager.py`,
  keep `lang` validation where it is (`document_persistence.py:17` and the `get_or_create` guard), and
  drop the `DocumentStore`-to-`DocumentManager` import. Land it after, or together with, the shared
  freshness read decision of
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`, so the shared read is written
  once in its final home.
- Option C (alternative): keep both splits and record here that they were measured and judged, with the
  sizes above as the evidence. Choose C only if the user prefers one-class-per-file as a standing rule;
  no current document states such a rule.
- Do not rename any class as part of a merge, and do not change any public signature: `ChunkFactory`,
  `DocumentStore`, and `DocumentManager` keep their names and constructor parameters.
- Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` in the same change wherever it names a
  merged module, so the docs do not cite a path that no longer exists.

## Target Files or Areas
- `scripts/rag/ingestion/embedding.py` (candidate A target)
- `scripts/rag/ingestion/chunk_preparation.py` (candidate A source)
- `scripts/rag/ingestion/document_manager.py` (candidate B target)
- `scripts/rag/ingestion/document_persistence.py` (candidate B source)
- `scripts/rag/ingestion/ingester.py` (`:30`, `:32` imports)
- `scripts/rag/ingestion/transaction_commit.py` (`:18` import)
- `tests/rag/ingestion/test_ingester.py`, `tests/rag/ingestion/test_rag_ingester.py`,
  `tests/rag/ingestion/test_ingestion_freshness.py` (import lines only)
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
- `tools/check_module_size_baseline.txt` (expected to need no change; see Constraints)

## Required Changes
- Record the measured sizes and the negative result of the 2 KB sweep in the ingestion documentation,
  so the sweep is not repeated.
- Candidate A: one module instead of two, no `_embed_and_store` wrapper, one less cross-module import.
- Candidate B: one module instead of two, no `DocumentStore`-to-`DocumentManager` import.
- All import sites and test imports updated in the same commit as the move.

## Constraints
- Merged modules must stay under the 32768 B gate: candidate A about 8.9 KB, candidate B about 9.6 KB,
  so no entry is added to `tools/check_module_size_baseline.txt`, and none is removed (no ingestion
  module appears in that baseline today, verified 2026-12-14 by `rg -n "rag/ingestion"
  tools/check_module_size_baseline.txt`).
- Public names and signatures do not change: `EmbeddingService.__init__` (`embedding.py:28-40`),
  `ChunkFactory.__init__` (`chunk_preparation.py:26-33`), `DocumentStore.__init__`
  (`document_persistence.py:22-34`), `DocumentManager.__init__` (`document_manager.py`), and every
  method signature stay as they are. This keeps the eleven `ChunkFactory(...)` and the many
  `DocumentStore(fake_db, DocumentManager(fake_db))` constructions in
  `tests/rag/ingestion/test_ingester.py:303-744` compiling unchanged apart from the import line.
- Existing `mock.patch` targets must keep resolving: `tests/rag/ingestion/test_ingester.py:447`, `:472`,
  `:492` patch `rag.ingestion.embedding.time.sleep`, which continues to exist under candidate A and is
  the reason candidate A merges into `embedding.py` rather than the other way round.
  `uv run python tools/check_mock_patch_targets.py` must stay green.
- Behavior must not change: the failure-reason vocabulary, the `(prepared_chunks, prepared_paths,
  failed_paths_with_reasons, embed_failed_count)` return shape, and the executor semantics (one pool
  per `prepare()` call, `chunk_preparation.py:43`) stay identical. Any behavior change is a separate
  decision from the worker-ownership issue, not part of a file merge.
- `docs/` citations of a merged module path must be removed in the same commit, because
  `uv run python tools/check_docs_consistency.py` and the canonical-source checks compare documentation
  claims against files that must exist.
- No change to `.importlinter`: the contracts are package-level and a merge inside `rag.ingestion` does
  not affect them.
- Do not merge anything in the crawler or chunk allocation in this change, to keep the three review
  batches' target files disjoint (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
  issue-target overlap discipline).

## Acceptance Criteria
- `wc -c scripts/rag/ingestion/*.py` shows either the current file set with the sizes recorded here, or
  one fewer file per accepted candidate with the merged module under 10 KB.
- `rg -n "_embed_and_store" scripts/rag/ingestion` returns nothing if candidate A is accepted.
- `rg -n "from rag.ingestion.chunk_preparation|from rag.ingestion.document_persistence" scripts tests`
  returns nothing for the accepted candidates.
- `uv run pytest tests/rag/ingestion -q`, `uv run ruff check`, `uv run mypy`, `PYTHONPATH=scripts uv run
  lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py`,
  and `uv run python tools/check_mock_patch_targets.py` are all clean.

## Testing Expectations
- No new test for a pure move: `tests/rag/ingestion/test_ingester.py` and
  `tests/rag/ingestion/test_rag_ingester.py` already construct `ChunkFactory` and exercise the embedding
  retry path through `patch("rag.ingestion.embedding.time.sleep")`. Confirm the counts are unchanged
  against the recorded baseline (1050 passed for `uv run pytest tests/rag -q`, 1058 for
  `uv run pytest tests/rag tests/agent/test_rag_get_cfg.py -q`, measured 2026-12-14).
- Add one test that a chunk embedding failure still yields the same `(path, reason)` pair and the same
  `embed_failed` count after the wrapper removal, since the wrapper was the only place that translated
  the union type.
- Mutation check: after candidate A, deleting the `isinstance(result, IngestionFailureReason)` branch in
  `prepare()` must fail a test; if nothing fails, the union dispatch has no coverage and that gap must
  be reported rather than papered over.
- If a merged module grows past 20 KB in a later change, `tools/check_module_size.py --top 5` must show
  it as the largest module in the package so the next review sees it.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: replace citations of a merged module with the
  surviving module, and describe `ChunkFactory` and `DocumentStore` as classes in their new files.
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md`: update the module inventory if it names the
  merged files.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: no change expected; verify no file path there
  names a merged module.

## Out of Scope
- The worker-ownership decision and the dead `EmbeddingService._workers` field - tracked in
  `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md`.
- The shared freshness read and `DocumentManager`'s duplicated SELECTs - tracked in
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- The unreachable `hasattr`/`isinstance` re-tests inside `prepare()` - tracked in
  `issues/20261214-215052_ingestrev008_unreachable-defensive-paths.md`; this merge makes that work
  smaller but does not perform it.
- Merging `content_extractor.py` and `language_resolver.py` - crawler batch.
- The chunk-splitter module set (`chunk_splitter.py`, `chunk_japanese.py`, `chunk_english.py`,
  `chunk_utils.py`) and `pipeline_utils.py`'s chunk-side vocabulary - chunk batch.
- Splitting `ingester.py` (26670 B) or `pipeline_utils.py` (18826 B): both are under the 32768 B gate,
  and `tools/split_module_nodes.py` exists for that direction if a later review decides otherwise.

## Dependencies
- Should land after `issues/20261214-215049_ingestrev005_embedding-service-dead-workers.md` (candidate
  A): the merge is simpler if the worker count already has one owner, and the merge itself is one of the
  options that issue's ownership question should consider before choosing a different fix.
- Should land after `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md` (parse
  once), so the moved code is already the final shape and is not moved twice.
- Candidate B should land with, or after,
  `issues/20261214-215047_ingestrev003_freshness-query-duplication.md`.
- `issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md` overlaps this issue for
  `chunk_preparation.py`'s module docstring: if candidate A is accepted, that docstring work is absorbed
  here; if Option C is chosen, 011 performs it.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: is one-class-per-file a standing rule in this repository, or is the module-per-concern wording in
  the ingestion docstrings descriptive of a past refactor only? No document states a module-count rule,
  and only a maximum-size gate exists, so Option C's premise is unconfirmed.
- 不明: is `ChunkFactory` expected to grow into the stage that writes chunk artifacts (making the name
  honest and the merge with `EmbeddingService` wrong), or is chunk writing permanently owned by
  `chunk_splitter.py`? The chunk batch's review of `chunk_splitter.py` is the place that question is
  answered.
- 不明: would merging `DocumentStore` and `DocumentManager` make the 9.6 KB module harder to test
  against the current split in `tests/rag/ingestion/test_ingestion_freshness.py` and
  `tests/rag/ingestion/test_ingester.py`, or is the current two-file split the reason those tests
  duplicate the freshness fixture setup (`test_ingestion_freshness.py:710` mirrors
  `tests/rag/ingestion/test_ingester_etag_guard.py`)?
- 不明: should the 2 KB sweep become a documented policy with a threshold, or stay a review-time
  judgement? Recording a numeric threshold without approval conflicts with the SHARED-006 confirmation
  rule (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

## AI Implementation Instruction
Do candidate A as a pure move: copy definitions, delete the wrapper, update the three import lines, and
run `uv run pytest tests/rag/ingestion -q` before touching anything else. Never merge two classes into
one class while merging files. Re-run `tools/check_module_size.py`, `tools/check_docstrings.py`, and
`tools/check_mock_patch_targets.py` after the move, and confirm no baseline grew.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215056
- **Related target files**: `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/document_manager.py`, `scripts/rag/ingestion/document_persistence.py`, `scripts/rag/ingestion/ingester.py`, `scripts/rag/ingestion/transaction_commit.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
