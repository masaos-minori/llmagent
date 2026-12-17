# The splitter's module docstring and two documentation lines still describe the pre-generation layout

## Priority
Low

## Summary
`scripts/rag/ingestion/chunk_splitter.py`'s module docstring says the output is
`rag-src/chunk/{stem}-{idx:04d}.json` with a 7-key payload, while the same file's CLI description
(`:656`) and the code both produce `{stem}-{generation_id}-{idx:04d}.json` with 17 keys. Two documentation
lines carry the same stale name: `docs/21_rag/rag_01_system_overview.md:84` and
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59`. Correct the three statements to the current
layout.

## Background
The flat generation layout (chunk files carrying a 16-hex generation id, a manifest, and a `{stem}.active`
pointer) is documented behavior
(`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`) and is built by
`chunk_file_name`/`manifest_path`/`pointer_path` (`pipeline_utils.py:360-372`). The module docstring
predates that change and was not updated with it. The same class of stale module docstring was filed for the
ingester half (`issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md`), the crawler half
(`issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md`), and the query half
(`issues/20261214-204014_piprev014_stale-docstring-claims.md`).

## Problem
- `chunk_splitter.py:5`: "saves them to rag-src/chunk/{stem}-{idx:04d}.json" - no generation id, no
  manifest, no pointer. The actual names come from `pipeline_utils.py:360-372` and are stated correctly at
  `chunk_splitter.py:656` (`description="Chunking: rag-src/*.json → rag-src/chunk/{stem}-{generation_id}-{idx:04d}.json"`)
  and `:155` ("writes them to rag-src/chunk/ for ingestion"). One file contradicts itself.
- `chunk_splitter.py:9` lists the output format as `{url, title, lang, source_file, chunk_index,
  chunk_type, content}` - 7 keys. The payload written by `_build_chunk_payload` (`:630-641`) carries 17:
  the four envelope keys (`schema_version`, `artifact_type`, `created_by`, `generation_id`), the eight
  `ChunkMetadata` keys (`:121-135`), and `chunk_index`, `chunk_type`, `content`, `normalized_content`,
  `code_blocks`. `read_chunk_json` accepts exactly those 17 - 13 in its `required_keys` literal plus
  `ENVELOPE_KEYS` - and rejects any other key (`pipeline_utils.py:259-280`).
- `docs/21_rag/rag_01_system_overview.md:84` lists `chunk_splitter.py`'s output as
  `rag-src/chunk/{stem}-{idx:04d}.json (JSON)` in the pipeline stage table, contradicting
  `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` on the same repository's own pages.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` argues the Japanese non-empty-content rule
  through "`{stem}-0000.json` (the completeness sentinel published last)". The sentinel that is published
  last is `{stem}-{generation_id}-0000.json` (`chunk_splitter.py:581-593`: "The -0000 sentinel is published
  last so its presence marks a complete set", sorted descending by `final_path.name`). The argument is
  correct; the file name it names is not.
- No gate catches these. `tools/check_contract_drift.py` compares the writer and reader key sets
  (`tools/_contract_manifests.py:158-164`, "No drift found" when run 2026-12-15), not prose. The docstring
  checker only records these four chunk modules as grandfathered `missing separator` violations
  (`tools/check_docstrings_baseline.txt:205-208`); it does not judge whether a docstring's claims are true.

## Reason for Change
- The module docstring is the first thing a contributor reads before opening a 682-line file, and right now
  it tells them the file names do not carry a generation id. That is the exact fact the generation design
  exists to make visible on disk.
- The stale 7-key list is the cheapest possible source of a wrong mental model of the strictest contract in
  the pipeline; the correct list is enforced one module away and cannot be violated silently.
- Documentation contradicting itself across pages (`rag_01:84` vs `rag_02_03:33`) costs the next reader more
  than either page being slightly terse.

## Implementation Intent
Three edits, all wording, no behavior:
1. Rewrite `chunk_splitter.py:2-13`'s module docstring to state the current pipeline position, the current
   artifact set (chunk files, manifest, active pointer) in name-shape terms, and to stop enumerating the
   payload keys - point at `read_chunk_json` as the place the key contract is enforced, so the list cannot
  drift again.
2. Replace the output column in `docs/21_rag/rag_01_system_overview.md:84` with the generation-scoped
   pattern the ingestion page already uses.
3. Replace `{stem}-0000.json` in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` with the
   generation-scoped sentinel name, keeping the sentence's argument intact.
Sequence: land after `issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md`, so the naming
vocabulary this docstring describes has already been consolidated into one set of builders.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:2-13` module docstring)
- `docs/21_rag/rag_01_system_overview.md` (`:84`)
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (`:59`)
- `tools/check_docstrings_baseline.txt` (`:205-208`, only if a grandfathered violation is removed)

## Required Changes
- The module docstring must name the generation-scoped file, manifest, and pointer and must not list the
  payload keys.
- Both documentation lines must use the generation-scoped names.
- If the docstring rewrite removes the `missing separator` violation for `rag/ingestion/chunk_splitter.py`,
  update the baseline in the same commit via `uv run python tools/check_docstrings.py --update-baseline`.

## Constraints
- No code behavior change: no name produced by `chunk_file_name`, `manifest_path`, or `pointer_path` is
  touched, and no payload key changes.
- Do not restate the 17-key payload list in the docstring or in `docs/`: `skills/DESIGN.md` docs content
  policy treats a copied field inventory as the thing to remove, and a second copy of the list is what
  drifted here.
- Do not edit `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:36` in this issue. It shows
  `{rag_src_dir}/registered/{stem}-{idx:04d}.json`, which is stale for the same reason (the router keeps
  the source file name, `file_routing.py:129`), but registered-artifact naming belongs to the ingestion
  batch: `issues/20261214-215054_ingestrev010_moved-source-journal-growth.md` and
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`.
- The four chunk modules stay in the docstring baseline unless their violations genuinely disappear.

## Acceptance Criteria
- `rg -n "\{stem\}-\{idx:04d\}" scripts/rag docs` returns nothing for chunk-side output names.
- `rg -n "\{stem\}-0000\.json" docs` returns nothing.
- The chunk_splitter module docstring and its CLI description agree about the artifact layout.
- `uv run python tools/check_docstrings.py` reports no new violations, and
  `uv run python tools/check_docs_content_policy.py` stays green.

## Testing Expectations
- No new tests: nothing executable changes.
- Run `uv run python tools/check_docstrings.py` and `uv run python tools/check_docs_content_policy.py`
  before and after, and record that the grandfathered count did not increase.
- `uv run pytest tests/rag/ingestion -q` must pass unchanged as the proof no behavior moved.

## Documentation Impact
- `docs/21_rag/rag_01_system_overview.md:84` (stage table) and
  `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:59` (sentinel sentence) are corrected in place.
  Keep the corrections to name shapes; do not add a payload table to either page.

## Out of Scope
- The registered-artifact name drift in `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md:36` and the
  routing behavior behind it (`file_routing.py:129`), owned by the ingestion batch.
- The `ChunkJsonRaw` / `is_already_processed` vocabulary
  (`issues/20261215-004512_chunkrev012_unused-chunk-vocabulary.md`) and the `ChunkMetadata` module
  attribution (`issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`), which the same docs
  page mentions in a different sentence.
- Adding a gate that checks docstring claims against code, which all four sibling batches record as a gap
  and none of them implements.

## Dependencies
- Order: after `issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md`, so the docstring
  describes the consolidated naming vocabulary.
- Related: `issues/20261214-215055_ingestrev011_module-docstring-class-miscount.md`,
  `issues/20261214-221012_crawlrev012_crawler-docstring-cli-claims.md`,
  `issues/20261214-204014_piprev014_stale-docstring-claims.md` (same finding class, different halves of the
  pipeline).

## Unresolved Questions
- 不明: whether the module docstring should keep the "Pipeline position: crawler → chunk_splitter →
  ingester" line (`chunk_splitter.py:12`), which duplicates `docs/21_rag/rag_01_system_overview.md`'s stage
  table. The sibling batches left the equivalent line in place; consistency argues for leaving it, the docs
  policy argues for removing it.

## AI Implementation Instruction
Edit three sentences and one module docstring. Do not add a payload key list to any file, and do not touch
code behavior.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004514
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `tools/check_docstrings_baseline.txt`
