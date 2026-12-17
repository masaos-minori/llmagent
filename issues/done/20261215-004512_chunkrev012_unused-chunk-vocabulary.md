# The chunk payload vocabulary named in the docs is unused in code

## Priority
Medium

## Summary
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:93` states that "the exact output JSON shape is
`ChunkJsonRaw`", but `ChunkJsonRaw` (`scripts/rag/ingestion/pipeline_utils.py:316-337`) has no use in any
module or test, and its optionality is weaker than what the reader actually enforces. The same page's
module summary credits `pipeline_utils.py` with "checking processed sentinels", which is
`is_already_processed` (`:352-354`) - also with no call sites, superseded by the generation pointer.

## Background
Three TypedDict names carry the payload contract in the documentation:
`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` says the JSON payload shapes "are defined by
`CrawlJsonPayload`, `ChunkJsonRaw`, and `ChunkMetadata` in `scripts/rag/ingestion/pipeline_utils.py`".
Measured against the code:
- `CrawlJsonPayload` (`pipeline_utils.py:56`) is real and used: `crawl_persister.py:18`, `:53-55`, `:94`,
  `:157` annotate the crawl payloads with it.
- `ChunkJsonRaw` (`pipeline_utils.py:316-337`) is not referenced anywhere except documentation:
  `rg -n "ChunkJsonRaw" scripts tests` returns nothing outside its own definition.
- `ChunkMetadata` is defined in `chunk_splitter.py:121-135`, not in `pipeline_utils.py`;
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md` owns that attribution fix.
The actual chunk payload contract lives in two code sites: the writer `_build_chunk_payload`
(`chunk_splitter.py:620-641`, annotated `dict[str, object]`) and the reader `read_chunk_json`
(`pipeline_utils.py:240`) with its inline `required_keys` literal (`:259-273`) plus `ENVELOPE_KEYS`.

## Problem
- `ChunkJsonRaw` is dead vocabulary that the documentation presents as authoritative. Three doc sites name
  it: `rag_02_03_ingestion_pipeline-chunksplitter.md:33`, `:93`, and
  `rag_02_08_ingestion_pipeline-shared.md:42` ("Provides the `ChunkJsonRaw` TypedDict for raw chunk/crawl
  JSON payload fields").
- Its shape contradicts the enforced shape. The reader requires `code_blocks`, `chunk_index`,
  `source_file`, `chunk_type`, `chunking_strategy`, `fetched_at`, `url`, `content`, `title`, `lang`, `etag`,
  `last_modified`, `normalized_content` (`pipeline_utils.py:259-273`) and rejects unknown keys
  (`:278-280`). `ChunkJsonRaw` marks all of those `NotRequired` (`pipeline_utils.py:321-331`) and adds the
  envelope keys as `NotRequired` too (`:332-338`). A contributor who types a chunk payload as
  `ChunkJsonRaw` would believe a missing `chunk_index` is legal; the reader raises `ChunkFormatError` for
  it.
- The writer does not use it either: `_build_chunk_payload` returns `dict[str, object]`
  (`chunk_splitter.py:630-641`), so the type constrains neither side of the artifact boundary.
- `is_already_processed` (`pipeline_utils.py:352-354`) has no call sites in `scripts/` or `tests/`
  (`rg -n "is_already_processed" scripts tests` matches only its definition). The skip decision it
  expresses - a sentinel file plus `force` - has been replaced by the generation pointer path
  (`chunk_splitter.py:286-293`, `:327-337`, `pipeline_utils.py:437-446`). No other module keeps a
  processed-sentinel file: `rg -n "sentinel" scripts/rag` finds only the `-0000` publish sentinel
  (`chunk_splitter.py:584`), which is a different mechanism.
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md:42` still credits the module with "checking processed
  sentinels", so the retired mechanism is documented as a current responsibility.
- No gate catches this class of drift. `tools/check_contract_drift.py` compares the writer and reader key
  sets of the pinned pair (`tools/_contract_manifests.py:158-164`) and reported "No drift found" when run
  2026-12-15, because the writer and reader agree. Nothing compares a type name that documentation calls
  authoritative against actual code usage, and `tools/check_docs_content_policy.py` only flags
  TypedDict/DTO-labelled *field tables* (`:567-591`), not prose that names a type as the output shape.

## Reason for Change
- Dead names in documentation are actively misleading here: the payload shape is the strictest contract in
  the ingestion pipeline, and the docs point at a TypedDict that neither writes nor validates it. The next
  contributor adds a key to `ChunkJsonRaw`, sees no error anywhere, and the key is rejected at ingest time.
- Retiring the function is the smaller half of this issue and can be decided independently: an uncalled
  public helper in a shared module is a maintenance surface with no consumer.
- The chunk batch is about to touch the same vocabulary
  (`issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` and
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`); settling which type is the
  payload contract first prevents a third definition.

## Implementation Intent
Two decisions, both of which end the drift; the owner picks them.
1. `ChunkJsonRaw`: either delete it, or make it load-bearing. Making it load-bearing means annotating
   `_build_chunk_payload`'s return with it and deriving the reader's `required_keys` from
   `ChunkJsonRaw.__annotations__` (with the `NotRequired` set computed, not hand-written). Delete it if the
   project intends the writer/reader pair plus `tools/check_contract_drift.py` to remain the contract.
   Doing neither is not an acceptable outcome: the documentation must stop naming a type that code ignores.
2. `is_already_processed`: delete it and remove the "checking processed sentinels" clause from
   `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md:42`. If the owner wants to keep it as a public
   utility for external scripts, it needs a test and a documented caller instead.
Recommendation: delete both, and keep the payload contract where it is already enforced
(`_build_chunk_payload` -> `read_chunk_json` -> `check_contract_drift.py`).

## Target Files or Areas
- `scripts/rag/ingestion/pipeline_utils.py` (`:316-337` `ChunkJsonRaw`, `:352-354` `is_already_processed`,
  `:240-313` `read_chunk_json`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:620-641` `_build_chunk_payload`)
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (`:33`, `:93`),
  `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` (`:42`)
- `tests/rag/ingestion/test_pipeline_utils_strict.py`, `tests/rag/ingestion/test_chunk_splitter.py`
  (`TestChunkPayloadKeyContract` `:971-1036`)

## Required Changes
- Remove `ChunkJsonRaw` and `is_already_processed`, or make each one actually used; state which in the
  change description.
- Correct the three documentation sentences so they name the module and mechanism that enforce the shape
  today, without restating the key list.
- Keep `CrawlJsonPayload` untouched: it is used by the crawler half.

## Constraints
- `read_chunk_json`'s accepted key set and its unknown-key rejection (`pipeline_utils.py:259-280`) must
  stay byte-compatible: existing `rag-src/chunk/` artifacts and the ingester depend on it.
- `tools/_contract_manifests.py:158-164` pins `_build_chunk_payload` -> `read_chunk_json`; if the writer's
  return type changes, the drift gate must still resolve both symbols.
- `pipeline_utils.py` is shared by the crawler, splitter, and ingester. Removing a public name is a
  cross-module edit even when the repository has no caller, and needs the owner's approval
  (`不明` recorded below).
- Do not remove `ENVELOPE_KEYS` or the envelope validation while editing either type: the same four keys
  are the subject of `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`.

## Acceptance Criteria
- No documentation page names a TypedDict as the chunk payload shape that code does not use, and no
  `scripts/rag/ingestion/` definition sits unused.
- `rg -n "ChunkJsonRaw|is_already_processed" scripts tests docs` returns either nothing or a definition
  with a real caller and a test.
- `uv run pytest tests/rag/ingestion -q`, `uv run python tools/check_contract_drift.py`, and
  `uv run python tools/check_docs_content_policy.py` stay green.

## Testing Expectations
- `TestChunkPayloadKeyContract` (`tests/rag/ingestion/test_chunk_splitter.py:971-1036`) and
  `tests/rag/ingestion/test_pipeline_utils_strict.py` must pass unchanged: they are the proof the enforced
  shape does not depend on `ChunkJsonRaw`.
- If `ChunkJsonRaw` is made load-bearing instead: add a test that a payload missing a required key fails at
  write time (static) and at read time (runtime), so the type is genuinely the contract.
- If `is_already_processed` is kept: add a direct test and name its caller; otherwise its deletion needs no
  new test.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33` and `:93`: name the mechanism that defines
  the shape (the writer/reader pair and the drift gate) rather than a TypedDict that is not used. Per
  `skills/DESIGN.md` docs content policy, delete the stale claim rather than restating it in more words.
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md:42`: remove the processed-sentinel responsibility
  from the module summary once the function is gone.

## Out of Scope
- The `ChunkMetadata` module attribution and the digest key duplication, owned by
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`.
- The envelope value literals, owned by
  `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md`.
- `CrawlJsonPayload` and the crawl-side payload shape, reviewed by the crawler batch.
- Merging small ingestion modules, owned by
  `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`.

## Dependencies
- Order: `issues/20261215-004502_chunkrev002_chunk-envelope-literals.md` and
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md` should land first, so the payload
  vocabulary is settled before a type is deleted or promoted.
- Related: `issues/20261215-004508_chunkrev008_skip-path-reparse.md` (the pointer-based skip that replaced
  the sentinel skip).

## Unresolved Questions
- 不明: whether `ChunkJsonRaw` was intended to become the shared payload type (an unfinished migration) or
  was left deliberately as documentation-only vocabulary. No rationale record was found.
- 不明: whether `is_already_processed` is used by an operational script outside the repository (for example
  a deploy or maintenance shell step). No caller exists in `scripts/`, `tools/`, or `deploy/`; deletion
  assumes none exists.
- 不明: whether the owner wants a gate that fails when documentation names an unused symbol. This batch
  records the gap but does not add a checker.

## AI Implementation Instruction
Delete or promote; do not add a new payload type. Keep `read_chunk_json`'s runtime validation exactly as
it is, and keep documentation edits to removing the stale claim.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004512
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`, `tests/rag/ingestion/test_pipeline_utils_strict.py`
