# Chunk grouping keys are defined twice and the generation hash reads them leniently

## Priority
Medium

## Summary
The eight document-level keys that identify a chunk generation are declared twice: as the
`ChunkMetadata` TypedDict in `scripts/rag/ingestion/chunk_splitter.py` and as the `_KEY_FIELDS` tuple in
`scripts/rag/ingestion/pipeline_utils.py`. `compute_chunk_generation_id` reads them with
`metadata.get(key)`, so a key present in one definition and absent from the other is silently excluded
from the digest instead of failing. Make one definition own the key list and make a mismatch fail loudly.

## Background
The generation id is the identity mechanism of the whole chunk lifecycle: `_write_chunk_files` skips the
rewrite when the pointer already names the computed id (`chunk_splitter.py:539-543`), and
`_generation_is_active` skips the source entirely when the stored generation validates
(`:286-293`, `:327-337`). The id is therefore only as strong as the field list it hashes, and that list
was written in two places when the flat generation layout was introduced.

## Problem
- `chunk_splitter.py:121-135` declares `ChunkMetadata` with `url`, `title`, `lang`, `fetched_at`, `etag`,
  `last_modified`, `source_file`, `chunking_strategy`.
- `pipeline_utils.py:42-51` declares `_KEY_FIELDS` with the same eight names in the same order. Nothing
  links the two: no shared constant, no assertion, no type dependency.
- `compute_chunk_generation_id` (`pipeline_utils.py:115-127`) hashes
  `[metadata.get(key) for key in _KEY_FIELDS]`. `Mapping.get` returns `None` for a missing key, so:
  - a key added to `ChunkMetadata` and `_extract_chunk_metadata` (`chunk_splitter.py:609-617`) but not to
    `_KEY_FIELDS` never enters the digest, and
  - a key removed from `ChunkMetadata` but left in `_KEY_FIELDS` hashes as `None` for every source.
  Neither case produces an error.
- The consequence is a stale generation treated as current. A new grouping key that changes chunk
  identity (for example a site or language variant field) would leave the id unchanged, so
  `chunk_splitter.py:539-543` logs "generation ... is already active" and returns without rewriting, and
  `:286-293` skips the source on the next run entirely.
- Tooling covers the wrong axis. `tools/_contract_manifests.py:158-164` pins the chunk pair
  `_build_chunk_payload` -> `read_chunk_json`, so a payload key added or renamed **is** caught by
  `tools/check_contract_drift.py` (run 2026-12-15: "No drift found"). The metadata -> digest axis has no
  gate at all.
- `ChunkMetadata`'s own docstring (`chunk_splitter.py:124-126`) claims "a missing key now fails at
  construction rather than producing a payload missing a key". That is a static-typing guarantee only:
  `TypedDict` performs no runtime check, `_extract_chunk_metadata` returns a plain dict literal, and
  `_build_chunk_payload` (`:620-641`) spreads `**metadata` into `dict[str, object]`.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` states that the payload shapes are
  defined by `CrawlJsonPayload`, `ChunkJsonRaw`, and `ChunkMetadata` "in
  `scripts/rag/ingestion/pipeline_utils.py`". `ChunkMetadata` is defined in `chunk_splitter.py`, so that
  sentence points at the wrong module.

## Reason for Change
- Two lists that must stay equal, joined by a lenient lookup, is the failure mode the digest was supposed
  to prevent: the whole generation design exists so a stale artifact is never mistaken for a current one
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`).
- The chunk batch expects payload and metadata vocabulary to change (this batch files
  `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` and
  `issues/20261215-004505_chunkrev005_chunk-document-carrier.md`), and each of those edits is one
  `ChunkMetadata` line away from a silent digest gap.
- A docs sentence that names the wrong module makes the duplication harder to find: a reader looking for
  `ChunkMetadata` searches `pipeline_utils.py` and finds `_KEY_FIELDS` instead.

## Implementation Intent
Single-source the key list and make the join strict.
1. Define the grouping keys once. The natural owner is `pipeline_utils.py` (it already owns `_KEY_FIELDS`
   and the digest), so `ChunkMetadata` should be built from it - for example by declaring
   `ChunkMetadata` in `pipeline_utils.py` and importing it in `chunk_splitter.py`, or by asserting at
   import time that `set(ChunkMetadata.__annotations__) == set(_KEY_FIELDS)`. Which of the two the
   project prefers is a `不明` recorded below; both remove the duplication.
2. Replace `metadata.get(key)` in `compute_chunk_generation_id` with `metadata[key]`, so a metadata dict
   missing a grouping key raises `KeyError` at digest time instead of hashing `None`.
3. Correct the module attribution in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` and
   state, in intent terms, which module owns the grouping keys.
Sequence matters: land `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` first, so this
issue's diff touches the metadata definition and the digest only.

## Target Files or Areas
- `scripts/rag/ingestion/pipeline_utils.py` (`:42-51` `_KEY_FIELDS`, `:115-127`
  `compute_chunk_generation_id`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:121-135` `ChunkMetadata`, `:605-617`
  `_extract_chunk_metadata`)
- `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py`
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (`:33`)

## Required Changes
- Remove the duplicate eight-name definition so one module owns the grouping-key list.
- Read the grouping keys with strict lookup in `compute_chunk_generation_id`.
- Add a test that asserts the metadata definition and the digest key list cover the same names.
- Correct the module attribution sentence in the chunk docs page.

## Constraints
- The digest must stay byte-identical for existing corpora: `_digest16` output feeds file names
  (`chunk_file_name`, `pipeline_utils.py:360-362`) and the active pointer, so any change in hashed order
  or content replaces every active generation and re-ingests every document.
- Key **order** in `_KEY_FIELDS` is part of the digest (`orjson.dumps(list(parts))`,
  `pipeline_utils.py:104-106`); a reordering is a behavior change even with the same names.
- `ChunkMetadata` is a `TypedDict` in `chunk_splitter.py` today; moving it to `pipeline_utils.py` changes
  an import in one module and no `.importlinter` contract (both are inside the `rag` package).
- The reader's accepted key set (`read_chunk_json`, `pipeline_utils.py:240-244`) and the drift gate pair
  (`tools/_contract_manifests.py:158-164`) must keep matching the payload; do not weaken either.

## Acceptance Criteria
- The eight grouping-key names exist in exactly one definition in `scripts/rag/ingestion/`.
- `compute_chunk_generation_id` raises on a metadata mapping that lacks a grouping key.
- A test proves the metadata definition and the digest key list cannot drift apart.
- Generation ids for a fixed corpus are unchanged before and after; `uv run pytest tests/rag/ingestion -q`,
  `uv run python tools/check_contract_drift.py`, and `uv run mypy scripts` stay green.

## Testing Expectations
- `tests/rag/ingestion/test_generation_lifecycle.py` (generation identity, pointer switch, cleanup) and
  `tests/rag/ingestion/test_chunk_splitter.py::TestGenerationScopedLayout` (`:2080`) are the
  byte-identity gate and must pass unchanged.
- Add one negative test: build a metadata mapping that omits a grouping key and assert a raised error
  rather than a computed id.
- Add one equality test between the metadata keys and the digest key list, so the next key addition is
  a compile-time failure in the test rather than a silent digest gap.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` must name the module that owns the
  payload shapes and the grouping keys correctly, and must not restate the key list itself.
- No new configuration or operational documentation is required; the digest rule is documented behavior
  already.

## Out of Scope
- Changing which fields participate in the digest (the eight names are the current contract).
- The envelope value literals: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`.
- `ChunkJsonRaw` and `is_already_processed`, which
  `issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md` handles.
- The ingester's parsing of chunk artifacts
  (`issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`).

## Dependencies
- Order: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` should land first.
- Related: `issues/20261215-004505_chunkrev005_chunk-document-carrier.md` (where the metadata values come
  from) and `issues/20261214-215047_ingestrev003_freshness-query-duplication.md` (the DB-side freshness
  rule that assumes generation identity is trustworthy).

## Unresolved Questions
- 不明: should `ChunkMetadata` move to `pipeline_utils.py` (single owner, one import added in
  `chunk_splitter.py`) or stay in `chunk_splitter.py` with an import-time equality assertion? The first
  is a cleaner ownership story, the second keeps the splitter's local vocabulary.
- 不明: whether the eight names are the intended *permanent* grouping contract, or a subset that should
  eventually drop `source_file` (a path-derived value that does not affect content). Not decided here.

## AI Implementation Instruction
Do not reorder `_KEY_FIELDS` and do not add or remove a key: this issue removes a duplicate definition and
one lenient lookup only. Prove generation ids are unchanged for a fixed corpus before merging, and keep
the docs edit to module attribution.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004507
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py`, `tests/rag/ingestion/test_pipeline_utils_strict.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
