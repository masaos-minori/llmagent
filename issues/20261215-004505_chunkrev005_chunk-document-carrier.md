# ChunkDocument doubles as a pre-chunk carrier with five placeholder fields

## Priority
Low

## Summary
`_crawl_to_chunk_document` (`scripts/rag/ingestion/chunk_splitter.py:56-72`) converts a validated
`CrawlDocument` into `ChunkDocument`, filling `chunking_strategy`, `chunk_index`, `source_file`,
`chunk_type`, and `normalized_content` with placeholder values, and leaves `generation_id` at its
default `""`. The splitter then reads none of those five fields. The convention is documented, but the
code does not express it: one DTO plays two roles, and `source_file` is derived twice from the same
input.

## Background
`docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:72-76` states the design intent: the type system is
supposed to express the crawl-to-chunk seam, "the splitter converts the `CrawlDocument` to a
`ChunkDocument` at the single `process_file` seam (`_read_source_data`), so the rest of the splitter
keeps operating on a `ChunkDocument`". `docs/21_rag/rag_04_dto-models-types.md:47-50` already records
the placeholder values ("crawl artifacts always set them to `"text"`/`""`/`""` ... crawl-stage values do
not exist yet"). This issue is therefore not about an undocumented hack; it is about the size of the
type the seam chooses to pass.

## Problem
- `chunk_splitter.py:58-72` writes `chunking_strategy="text"` (`:67`), `chunk_index=0` (`:68`),
  `chunk_type=""` (`:70`), `normalized_content=None` (`:71`), and `source_file=src_path.name` (`:69`);
  `generation_id` keeps its `models_data.py:41-42` default of `""`.
- None of the five is read by the splitter. The fields the splitter actually reads are `url`, `title`,
  `lang`, `content`, `code_blocks`, `etag`, `last_modified`, `fetched_at`
  (`:365-384`, `:472-505`, `:605-620`). The chunking strategy the payload carries is the separately
  computed value at `:299` and passed as its own argument to `_write_chunk_files` (`:511-517`, `:537`),
  not `data.chunking_strategy`.
- `source_file` is derived from the same `src_path` twice: `chunk_splitter.py:69` (into the carrier) and
  `:616` (into the metadata the payload spreads, `"source_file": src_path.name`). Only the second
  reaches the file.
- `chunk_index=0` is indistinguishable from the real index of the first chunk of a generation, and
  `ChunkDocument` is also the type the *reader* returns (`pipeline_utils.py:240-244`, used by
  `validate_generation` at `:425-434` for the contiguity check). Today the two roles cannot be confused
  only because `generation_id=""` fails `_GENERATION_ID_RE` (`pipeline_utils.py:98-100`) - a guard
  several layers away from the point of confusion.
- `models_data.py:25-42` declares `chunking_strategy`, `chunk_index`, `source_file`, and `chunk_type` as
  non-default required fields, so the placeholders exist only at construction sites, not in the type.

## Reason for Change
- A DTO whose required fields are routinely filled with dummies invites the next caller to read them:
  the natural edit `metadata["source_file"] = data.source_file` looks equivalent and works, so the
  duplicate derivation at `:627` never gets noticed and the two derivations can drift.
- `docs/21_rag/rag_04_dto-models-types.md:32` titles the DTO "Chunk data passed between pipeline
  stages", while this use is *before* any chunk exists. The docs carry the caveat in a sub-bullet
  (`:47-50`); the type itself carries none.
- The splitter is where the chunk artifact is written, so it is the one module where a wrong field read
  would be written to disk and hashed into the generation id
  (`pipeline_utils.py:115-127`).

## Implementation Intent
Two options, and the lighter one is the recommendation:
1. Keep `ChunkDocument` and make the seam honest in place: state in `_crawl_to_chunk_document`'s
   docstring which fields are placeholders and MUST NOT be read, and drop the redundant derivation so
   `source_file` has exactly one source inside the splitter.
2. Introduce a dedicated pre-chunk carrier (a narrow frozen DTO in `scripts/rag/models_data.py` holding
   the eight fields the splitter reads) and type `_read_source_data`, `_build_chunk_list`,
   `_build_text_triples`, `_is_markdown_source`, and `_extract_chunk_metadata` against it. This makes
   the placeholders unrepresentable, but it edits the shared DTO module and changes the seam the docs
   describe, so it requires the owner's explicit approval before implementation.
Do not start with option 2: it changes `scripts/rag/models_data.py`, which every RAG stage imports.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:56-72`, `:365-384`, `:463-505`, `:605-641`)
- `scripts/rag/models_data.py` (option 2 only, `:25-56`; needs owner approval)
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` (`:72-76`), `docs/21_rag/rag_04_dto-models-types.md`
  (`:32-50`)

## Required Changes
- Record a single derivation of `source_file` inside the splitter and state which of the carrier's
  fields are placeholders.
- Under option 2 only: add the narrow carrier, switch the five splitter signatures, and update the two
  documentation pages so the DTO roles match the code.
- Under both options: leave `read_chunk_json` and the reader-side use of `ChunkDocument` untouched.

## Constraints
- No behavior change: the payload written by `_build_chunk_payload` (`:620-641`) must stay byte-identical,
  because chunk content and metadata feed `compute_chunk_generation_id`
  (`pipeline_utils.py:115-127`).
- `scripts/rag/models_data.py` is imported by the whole RAG layer; an edit there is cross-stage and
  must be approved by the owner first (`不明` below).
- The ingester-side consumer of the written artifact is out of this batch:
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`.

## Acceptance Criteria
- Inside `chunk_splitter.py`, `source_file` for the written payload has one derivation, and no code path
  reads a field that `_crawl_to_chunk_document` fills with a placeholder.
- Either the carrier's docstring names the placeholder fields, or the carrier type makes them
  unrepresentable (option 2).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, and `uv run python tools/check_contract_drift.py`
  stay green.

## Testing Expectations
- `tests/rag/ingestion/test_chunk_splitter.py::TestChunkPayloadKeyContract` (`:971-1036`) must pass
  unchanged: it locks the payload key set that the metadata builder produces.
- Add one assertion that the payload's `source_file` equals the source file name and `chunking_strategy`
  equals the strategy computed at `chunk_splitter.py:299`, so the two derivations cannot drift silently.
- Option 2 additionally: `tests/rag/ingestion/test_generation_lifecycle.py` and
  `tests/rag/ingestion/test_pipeline_utils_strict.py` must pass unchanged, proving the reader side was
  not touched.

## Documentation Impact
- Option 1: no user-facing documentation change (module docstring only).
- Option 2: `docs/21_rag/rag_04_dto-models-types.md` must state the two DTO roles (validated chunk
  artifact vs pre-chunk source carrier) and `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md:72-76`
  must describe the new seam. Describe roles and boundaries; do not paste field lists into `docs/`.

## Out of Scope
- Changing `ChunkDocument`'s field set or defaults for the reader side.
- The envelope literals in the payload builder: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`.
- The `isinstance` guards on model-typed fields: `issues/20261215-004506_chunkrev006_unreachable-type-guards.md`.
- Crawl-side DTO use (`read_crawl_json`, `CrawlDocument`), which the crawler batch reviews.

## Dependencies
- Depends on owner approval for editing `scripts/rag/models_data.py` (option 2 only).
- Related: `issues/20261215-004506_chunkrev006_unreachable-type-guards.md` (the guards exist because the
  carrier's types are trusted inconsistently) and
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md` (the metadata the carrier
  feeds).

## Unresolved Questions
- 不明: does the owner want a separate pre-chunk DTO at all, given `docs/21_rag/rag_04_dto-models-types.md:47-50`
  already documents the placeholder convention as intended?
- 不明: whether `chunk_index=0` should instead be an obviously invalid sentinel, or whether the
  `generation_id=""` rejection at `pipeline_utils.py:98-100` is considered a sufficient containment.

## AI Implementation Instruction
Prefer option 1 unless the owner approves option 2 in writing. Do not change any written payload byte.
Do not edit `scripts/rag/models_data.py` without that approval. Keep `docs/` edits to roles and
boundaries, not field tables.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004505
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/models_data.py`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`, `docs/21_rag/rag_04_dto-models-types.md`
