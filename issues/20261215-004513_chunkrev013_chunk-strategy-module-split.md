# No chunk-allocation module is under 2 KB, and the splitter's size is orchestration rather than chunking rules

## Priority
Low

## Summary
The 2 KB consolidation review for the chunk allocation has a negative result: none of the chunk-side
modules is under 2 KB, and the sub-2 KB candidates in `scripts/rag/ingestion/` belong to other batches
already filed. This issue records that measurement and its decisions, and evaluates whether
`chunk_splitter.py` (29704 B) should be split - concluding it should not be split on size grounds, because
its remaining bulk is generation orchestration and configuration, which this batch is already consolidating
in place.

## Background
The review instruction for this batch includes "consider merging files smaller than 2 KB". The batch covers
`chunk_splitter.py`, `chunk_japanese.py`, `chunk_english.py`, `chunk_utils.py`, and the chunk-side vocabulary
of `pipeline_utils.py`. Two neighboring chunk modules - `chunk_preparation.py` and `chunk_grouping.py` - are
already owned by `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`, which lists them in
its measured candidate table (`:22-25`) and analyzes `chunk_preparation.py` -> `embedding.py` as Candidate A
(`:50-60`). The only sub-2 KB pair in the ingestion area, `content_extractor.py` (1515 B) and
`language_resolver.py` (1102 B), was handed to the crawler batch as
`issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`.

## Problem
Measured 2026-12-15 with `wc -c` / `wc -l` (`rag-src` untouched, source tree only):

| file | bytes | lines | 2 KB or less | owner |
| --- | --- | --- | --- | --- |
| `scripts/rag/ingestion/chunk_preparation.py` | 3620 | 94 | no | `ingestrev012` |
| `scripts/rag/ingestion/chunk_grouping.py` | 4317 | 112 | no | `ingestrev012` |
| `scripts/rag/ingestion/chunk_english.py` | 4995 | 125 | no | this batch |
| `scripts/rag/ingestion/chunk_utils.py` | 5866 | 166 | no | this batch |
| `scripts/rag/ingestion/chunk_japanese.py` | 8881 | 208 | no | this batch |
| `scripts/rag/ingestion/pipeline_utils.py` | 18826 | 507 | no | shared, this batch reviews its chunk-side vocabulary only |
| `scripts/rag/ingestion/chunk_splitter.py` | 29704 | 682 | no | this batch |
| `scripts/rag/ingestion/__init__.py` | 90 | 2 | yes | excluded: package marker, not a concern module |

- Nothing in the allocation is at or under 2048 B. The smallest substantive module is
  `chunk_preparation.py` at 3620 B, and it is another batch's file.
- `tools/check_module_size.py` reports ALL OK for this allocation: the 32768 B ceiling is not exceeded, and
  `tools/check_module_size_baseline.txt` contains no entry for any chunk module, so none is grandfathered -
  `chunk_splitter.py` at 29704 B sits 3064 B under the ceiling with no baseline protection.
- The size of `chunk_splitter.py` is not caused by chunking rules: the language strategies are already
  extracted (`ChunkEnglishMixin` in `chunk_english.py`, `ChunkJapaneseMixin` in `chunk_japanese.py`, the
  shared loop in `chunk_utils.py`). What remains in the 682 lines is: configuration validation
  (`:138-149` `_require_int`, `:157-216` `__init__`), result DTOs and failure mapping (`:83-118`), the
  per-file orchestration (`:220-337`), markdown/code chunking hosts (`:363-459`), the generation write and
  publish sequence (`:461-641`), and the CLI (`:653-681`).
- Those blocks are not independent concerns: `_write_chunk_files` (`:511-579`) is the only place that joins
  the metadata builder (`:605-617`), the digest, the publish order (`:581-593`), validation, and cleanup
  (`:595-603`). Extracting the CLI or the config validation alone would move a few dozen lines and add a
  module whose only caller is one class.

## Reason for Change
- The batch's requirement asks for a consolidation decision, and "no candidate exists" is a decision that
  has to be written down somewhere a later reviewer can find; otherwise the next pass re-measures the same
  files.
- Recording the rejected merges is also what keeps this batch from colliding with
  `ingestrev012` and `crawlrev011`, which already own the two live merge candidates in the same package.
- The size measurement is the precondition for the split question the other chunk issues raise:
  `issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md` moves the Sudachi adapter, and
  `issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md` is where the "should this file be
  smaller" decision is settled rather than being applied piecemeal by five other issues.

## Implementation Intent
No merge in this allocation. Two explicit non-actions and one conditional action:
1. Non-action: do not merge `chunk_english.py` (4995 B) into `chunk_utils.py` (5866 B) or
   `chunk_grouping.py` (4317 B). The English mixin is a strategy behind a host, `chunk_utils.py` is the
   shared loop both strategies call, and `chunk_grouping.py` is ingester-side (`ingestrev012`'s file). The
   three have a caller/callee relationship, not a shared concern, and the existing import direction
   (`chunk_english.py` -> `chunk_utils.py`) is already one-way.
2. Non-action: do not create a new module to reduce line count. `chunk_splitter.py` is under the
   `tools/check_module_size.py` ceiling and has no baseline entry, so size is not a gate failure, and a
   split whose only consumer is `ChunkSplitter` would move the boundary without moving a concern.
3. Conditional action: if the owner wants the file smaller, the seam worth cutting is configuration
   validation - `_require_int` (`chunk_splitter.py:138-149`) plus the validated-settings construction
   (`:157-216`) - because that block is a self-contained contract (config dict in, `ChunkSettings` out) with
   no dependency on generation state. That decision belongs to the owner, not to this review.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (structure only: `:83-149`, `:157-216`, `:461-641`)
- `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_utils.py`,
  `scripts/rag/ingestion/chunk_japanese.py` (size review, no planned change)
- `tools/check_module_size.py`, `tools/check_module_size_baseline.txt` (status check only)

## Required Changes
- None in code, unless the owner selects the conditional seam in Implementation Intent 3.
- Record in `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` only if a module is added or removed: that
  page lists the ingestion modules, and it must not list a module that does not exist.

## Constraints
- Do not edit `chunk_preparation.py` or `chunk_grouping.py` from this issue: they are
  `ingestrev012`'s targets and editing them from two issues creates conflicting move plans.
- Do not edit `content_extractor.py` or `language_resolver.py`: `crawlrev011` owns them.
- Any new module must stay inside `rag/ingestion/` and keep `.importlinter`'s contracts intact; the current
  contracts are package-level (`rag` must not import `agent` or `mcp_servers`, `.importlinter:44-51`) and
  contain no rule inside `rag`, so a chunk-side module split cannot be validated by them.
- `tools/check_module_size.py` treats its baseline as a ceiling, not a license (`:10-16`): a new module must
  come in under 32768 B, and shrinking `chunk_splitter.py` must not be achieved by moving code into a
  baselined file.

## Acceptance Criteria
- Either the review conclusion stands as recorded here (no merge, no split), or the owner selects the
  configuration seam and a follow-up issue is filed for it.
- `uv run python tools/check_module_size.py` reports no chunk-module violation and no stale baseline entry.
- No file is created or deleted in `scripts/rag/ingestion/` by this issue.

## Testing Expectations
- No new tests. The gate run is the verification: `uv run python tools/check_module_size.py` and
  `uv run pytest tests/rag/ingestion -q` unchanged.
- If the conditional seam is chosen: `tests/rag/ingestion/test_chunk_splitter.py` config-validation tests
  must pass unchanged, and the moved names must keep their import path or every importer is updated in the
  same commit.

## Documentation Impact
- None required today. If Implementation Intent 3 is executed, `docs/21_rag/
  rag_02_08_ingestion_pipeline-shared.md` (module list) and `docs/21_rag/
  rag_02_03_ingestion_pipeline-chunksplitter.md` (module overview) must name the new module and nothing else
  changes; describe responsibilities, not file inventories.

## Out of Scope
- Merging `chunk_preparation.py` into `embedding.py` and the `document_persistence.py` ->
  `document_manager.py` move: `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`.
- Merging `content_extractor.py` and `language_resolver.py`:
  `issues/20261214-221011_crawlrev011_merge-crawler-wrapper-modules.md`.
- Merging small query-side RAG modules: `issues/20261214-204013_piprev013_merge-small-rag-modules.md`.
- Splitting `pipeline_utils.py` as a whole: this batch reviews only its chunk-side vocabulary
  (`issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`,
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`,
  `issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md`).

## Dependencies
- Order: this conclusion should be recorded before the other chunk issues are implemented, so that
  `issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md` and
  `issues/20261215-004509_chunkrev009_discard-counter-ownership.md` do not each invent a new module.
- Related: `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md` (adjacent files this issue
  deliberately does not touch).

## Unresolved Questions
- 不明: whether "merge files under 2 KB" is a threshold rule or a proxy for "modules that hold no
  independent concern". Under the threshold reading this batch has no work; under the concern reading,
  `chunk_english.py` and `chunk_utils.py` are the pair someone will eventually propose merging, and this
  issue is the record against which that proposal must argue.
- 不明: whether a one-concern-per-module rule is codified anywhere for `scripts/rag/`. The `.importlinter`
  contracts are package-level only, so no tool enforces module granularity inside `rag`.
- 不明: whether the reviewer wants a hard internal target below the 32768 B gate limit for new modules. No
  such target is recorded in `rules/`.

## AI Implementation Instruction
Do not merge or split anything under this issue. Run the size gate, record its output, and stop. If the owner
selects the configuration seam, open a separate issue for it rather than extending this one.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004513
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_japanese.py`, `tools/check_module_size.py`
