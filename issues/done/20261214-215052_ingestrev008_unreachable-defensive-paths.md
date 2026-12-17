# Defensive re-checks after the strict reader can never fire and read as live requirements

## Priority
Medium

## Summary
The strict chunk reader already guarantees field presence and type, yet five ingestion modules
re-test the same guarantees with branches that cannot execute: an empty-URL branch, two
`or ""` fallbacks on validated non-empty strings, a `is not None` test on a validated integer, an
`isinstance` test on a field typed `str | None`, and a `hasattr` test on an enum member. Remove the
unreachable code or state why each check is required, so the reader's contract is the only place
these rules are written.

## Background
`scripts/rag/ingestion/pipeline_utils.py:240-313` (`read_chunk_json`) is the single producer of
`ChunkDocument` values on the ingestion path. It enforces an exact key set (`:258-280`), the
envelope and generation id (`:281`), and per-field rules (`:283-297`) through helpers whose
guarantees are explicit:

- `_validate_str` (`pipeline_utils.py:130-135`) rejects a missing, non-string, or empty value, so
  `url`, `content`, `lang`, `chunk_type`, `chunking_strategy`, and `fetched_at` are non-empty
  strings.
- `_validate_int_non_negative` (`:291`) makes `chunk_index` an `int` >= 0, never `None`.
- `_validate_nullable_str` (`:146-152`) makes `normalized_content`, `etag`, and `last_modified`
  `str | None`.
- `_validate_str_or_empty` (`:138-143`) allows `source_file` to be an empty string.
- `chunk_type` is additionally restricted to `("text", "code")` at `:294-295`.

`ChunkDocument` (`scripts/rag/models_data.py:25-42`) carries those types: `url: str`,
`chunk_index: int`, `chunk_type: str`, `normalized_content: str | None`.

Verified 2026-12-14, the re-check sites downstream of that reader:

1. `scripts/rag/ingestion/chunk_grouping.py:92-100` - `url: str = data.url or ""` then
   `if not url:` logs "url field missing" and records `VALIDATION_FAILED`. `_validate_str` has
   already raised `ChunkFormatError`, which the `except` at `:83-91` reports as `parse_failed`, so
   the branch and its rejection reason are unreachable.
2. `scripts/rag/ingestion/file_routing.py:303-305` - `url = chunk_data.url or ""` then `if url:`
   adds the `url` key. `url` is always non-empty here, and `chunk_data.url` is already the same
   value used at `:303`. The same module repeats the pattern at `:149` (`chunk_url =
   chunk_data.url or ""` inside the move-failure handler).
3. `scripts/rag/ingestion/file_routing.py:307-309` - `chunk_index_raw = chunk_data.chunk_index`
   then `if chunk_index_raw is not None:`. `_validate_int_non_negative` guarantees an int, so the
   guard is always true, and the name (`_raw`) implies an unvalidated value that the code does not
   hold.
4. `scripts/rag/ingestion/embedding.py:94-99` - `nc_raw if isinstance(nc_raw, str) and nc_raw else
   None` re-tests a `str | None` the reader already narrowed; `chunk_type: str = data.chunk_type or
   ""` adds a fallback for a value `_validate_str` and `:294-295` already restricted;
   `source_file: str = data.source_file or ""` is a no-op that turns an empty string into the same
   empty string.
5. `scripts/rag/ingestion/chunk_preparation.py:56-58` - `result.value if hasattr(result, "value")
   else str(result)`. `result` is `IngestionFailureReason` at that point
   (`isinstance(result, IngestionFailureReason)` at `:55`), and `IngestionFailureReason` is a
   `StrEnum` (`scripts/rag/exceptions.py:51`), so `hasattr` is always true.
6. `scripts/rag/ingestion/chunk_preparation.py:62-65` - the `else` branch that reports "unexpected
   result type" cannot be selected: `_embed_and_store` (`:77-81`) declares
   `PreparedChunk | IngestionFailureReason`, and that declaration is a 1:1 pass-through of
   `EmbeddingService.embed_and_store` (`scripts/rag/ingestion/embedding.py:84-86`), whose only
   returns are `PreparedChunk` (`:133-141`) and the three reasons (`:91`, `:116`, `:132`).

`ChunkDocument` has one other producer, `scripts/rag/ingestion/chunk_splitter.py:56-58`
(`_crawl_to_chunk_document`), but that instance only feeds the splitter's own artifact writer
(`chunk_splitter.py:511`): the ingestion path consumes written artifacts through
`read_chunk_json`, so no splitter-built document reaches the sites above.

## Problem
- The unreachable branches look like live requirements to a reader and to a reviewer: they name
  behaviors ("url field missing", "unexpected result type", a missing `chunk_index` key in the
  error sidecar) that no run can produce, and no test can reach without bypassing the reader.
- Each one is a second statement of a rule the reader owns, so the strict reader's contract and the
  downstream re-checks can drift without any failure appearing: relaxing `_validate_str` would make
  site 1 and 2 live, tightening it changes nothing, and today neither direction is visible.
- The unreachable rejection reason in site 1 (`VALIDATION_FAILED` for a missing url) inflates the
  apparent rejection vocabulary of the grouping stage: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:111-116`
  describes grouping rejections in terms the code cannot actually produce for that case.
- The `hasattr` and `isinstance` tests imply the values might not be what the declared types say,
  which undermines the typed-model contract that `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`
  relies on to carry a validated `ChunkDocument` forward.

## Reason for Change
- Single source of validation rules is this repository's established direction for this pipeline
  (`issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md`,
  `issues/20261214-204004_piprev004_drop-unused-rag-vocabulary.md`).
- The parse-once restructuring in `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`
  is where these values get passed across module boundaries; re-checks written at the new
  boundaries would multiply the same unreachable code, so this cleanup is best done as part of, or
  immediately before, that restructuring.
- Deleting the dead branches also removes the last reason to keep the private read alias in
  `ingester.py`, since the alias exists only to feed these re-checks.

## Implementation Intent
- Delete the unreachable branches and fallbacks listed above, keeping only the checks that can
  actually differ from the reader's guarantees (`source_file` may legitimately be empty at
  `file_routing.py:311-313`; that one stays).
- Where a defensive check is genuinely wanted, replace it with an assertion-style statement that
  names the guarantee and the module that provides it, so the intent is explicit instead of a
  silent fallback that changes data (`or ""` silently invents a value).
- For site 1, remove the `VALIDATION_FAILED` path for a missing url entirely: an unreadable or
  malformed payload is already `parse_failed` through the `except ChunkFormatError` branch, which is
  what the documentation describes.
- For site 6, keep the `isinstance` dispatch (it is the discriminated union), but drop the
  unreachable `else` and let the exhausted union be the compile-time guarantee; if a runtime guard
  is required for a future producer, make it raise rather than append an "unexpected result type"
  reason string.
- Confirm with a type checker (`uv run mypy`) that the remaining code needs no narrowing after the
  deletions; if narrowing is required for a `str | None` field, use an explicit `None` test rather
  than `isinstance`.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_grouping.py`
- `scripts/rag/ingestion/embedding.py`
- `scripts/rag/ingestion/file_routing.py`
- `scripts/rag/ingestion/chunk_preparation.py`
- `scripts/rag/ingestion/pipeline_utils.py` (reference for the guarantees; no change intended)
- `tests/rag/ingestion/test_chunk_grouping.py`, `tests/rag/ingestion/test_file_routing.py`

## Required Changes
- Remove `chunk_grouping.py:92-100`'s empty-url branch and its `VALIDATION_FAILED` rejection.
- Remove the `or ""` fallbacks at `file_routing.py:149`, `:303`, and `embedding.py:98-99`.
- Remove the `is not None` guard at `file_routing.py:307-309` and rename `chunk_index_raw` to match
  the validated value.
- Replace `isinstance(nc_raw, str)` at `embedding.py:94-96` with a plain falsy check that only
  handles `None` and empty string.
- Remove `hasattr(result, "value")` at `chunk_preparation.py:56-58` and the unreachable `else`
  branch at `:62-65`.
- Keep `_validate_*` helpers and `read_chunk_json` unchanged.

## Constraints
- Rejection behavior must not change for cases that are reachable today: malformed JSON, missing
  keys, unknown keys, invalid `chunk_type`, and empty `content` all still produce one
  `(path, reason)` entry, a per-file WARNING, and a `failed/` move with a `.error.json` sidecar.
- The `.error.json` sidecar's key rules stay as documented: envelope keys always, payload-derived
  keys only when the payload is readable
  (`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md:112-115`). Removing the always-true
  `if url:` and `chunk_index_raw is not None` tests must not remove those keys from a readable
  payload's sidecar.
- `IngestionFailureReason.VALIDATION_FAILED` stays in the enum: it is produced by
  `embedding.py:132` and by the invalid-URL branch at `chunk_grouping.py:102-110`.
- Do not weaken `read_chunk_json` to make the deletions type-clean; the reader is the owner of these
  rules.
- If a deletion makes a test that forced the dead branch necessary, adapt the test to the reachable
  behavior instead of deleting assertions.

## Acceptance Criteria
- `rg "or \\\"\\\"" scripts/rag/ingestion` shows no fallback on a field `read_chunk_json` guarantees
  non-empty.
- `rg "hasattr\\(" scripts/rag/ingestion` returns nothing.
- No ingestion module reports a rejection reason for a condition the strict reader already rejects.
- `uv run mypy` is clean without new `isinstance` narrowing, and `uv run pytest tests/rag/ingestion -q`
  is green.

## Testing Expectations
- Mutation check: making `_validate_str` accept an empty `url` (`pipeline_utils.py:133`) must fail at
  least one existing test after the deletions; if nothing fails, add a test that a payload with an
  empty `url` is rejected as `parse_failed` before grouping sees it.
- Mutation check: changing `chunk_index` validation to allow `None` must fail a test rather than
  silently drop the `chunk_index` key from the sidecar.
- Keep `tests/rag/ingestion/test_file_routing.py` sidecar key assertions, and keep the
  unreadable-payload sidecar case (`file_routing.py:279-293`).
- Add one test asserting the grouping stage never emits `VALIDATION_FAILED` for a missing-`url`
  payload, and emits `parse_failed` instead.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`: the grouping-rejection wording, so the
  reasons listed are the ones the code can produce.
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: state that the strict reader is the only
  place these field rules are enforced, and downstream stages trust it.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: remove any implication that a missing `url`
  field is a distinct validation failure if it appears there.

## Out of Scope
- The parse-once restructuring itself and the duplicated group re-validation loop - tracked in
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`.
- Adding runtime type validation for cross-process producers (for example a hand-edited artifact):
  that is a policy decision about the artifact boundary, not this cleanup.
- `chunk_splitter.py`'s own use of `ChunkDocument` and its envelope writer - chunk review batch.
- The `_embed_and_store` delegation shim's ownership question, covered by
  `issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md`.

## Dependencies
- Should land together with, or immediately after,
  `issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md`: the same values cross
  the same boundaries in both changes.
- No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`.

## Unresolved Questions
- 不明: does the pipeline intend to defend against hand-edited or legacy artifacts under `chunk/`,
  which would justify some re-checks as real behavior rather than dead code? No document states an
  artifact-trust policy.
- 不明: should `file_routing.write_error_metadata` keep emitting `url` and `chunk_index`
  unconditionally once the always-true guards are removed, or should it keep conditional keys for a
  future readable-but-partial payload?
- 不明: is a runtime guard (raise) acceptable inside `ChunkFactory.prepare`, or must every failure
  stay a `(path, reason)` tuple as the routing contract implies?

## AI Implementation Instruction
Delete the unreachable branches only after re-reading `read_chunk_json` and its helpers to confirm
each guarantee, and run mypy after each file rather than at the end. Do not weaken validation to
make code type-clean. Where a fallback silently invents a value (`or ""`), prefer removing it over
replacing it with a comment.

## Traceability
- **Workflow phase**: `python-code-review` (scripts/rag/ingestion ingester review) -> `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-215052
- **Related target files**: `scripts/rag/ingestion/chunk_grouping.py`, `scripts/rag/ingestion/embedding.py`, `scripts/rag/ingestion/file_routing.py`, `scripts/rag/ingestion/chunk_preparation.py`, `scripts/rag/ingestion/pipeline_utils.py`
