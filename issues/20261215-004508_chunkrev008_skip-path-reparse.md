# The skip path parses the whole source file to obtain one log field

## Priority
Low

## Summary
When a source already has a valid active generation, `process_file` still reads, JSON-decodes,
envelope-validates, and DTO-constructs the source file for the sole purpose of logging its `url`
(`scripts/rag/ingestion/chunk_splitter.py:286-293`). The parsed document is then discarded. Make the skip
record identify the source without a second full parse, and make an unreadable source on that path
visible instead of silent.

## Background
The skip decision is the hot path of the chunk stage: `deploy/setup_services.sh` runs the splitter over
`rag-src/`, and in steady state every source that was chunked on a previous run takes this branch
(`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`: "A rerun with `force=False` is skipped
when the pointer names a generation that validates completely"). Behavior is test-locked at
`tests/rag/ingestion/test_chunk_splitter.py:1893-1901` and `:2107`.

## Problem
- `chunk_splitter.py:286-293`: on the skip branch the code calls `_read_source_data(src_path)`, which
  performs `read_crawl_json` (file read, `orjson.loads`, `validate_envelope`, per-field validation) and
  `_crawl_to_chunk_document` construction, only to emit
  `logger.info("skip (already chunked)", extra={"url": chunk_doc.url})`. The constructed document is
  never used.
- If that read fails, `_read_source_data` returns `None` (`:463-469`), the `if chunk_doc is not None`
  guard (`:288`) suppresses the log entirely, and the function returns 0 - so `_iter_file_outcomes`
  classifies the file as `skipped` (`:238-239`) with no log line at all. An already-chunked source that
  has become unreadable is therefore invisible in the run summary.
- No test asserts the `url` field of the skip record: `rg -n "already chunked" tests` returns nothing,
  and `docs/21_rag/rag_05_03-logging.md:42-43` documents a field contract for the *discard* record only,
  not for the skip record. The `url` on this line is not a contracted field.
- The skip branch already knows two cheaper, more useful identifiers: the stem and the active generation
  id read by `_generation_is_active` -> `read_pointer` (`:327-337`, `pipeline_utils.py:437-446`). The
  generation id is discarded because `_generation_is_active` returns only `bool`.

## Reason for Change
- The parse is work done purely for a log line, on the path that runs for every unchanged source on
  every run. It is also the only place where a full source validation is performed without producing a
  chunk, which makes the cost invisible in the code: the reader sees a read and cannot tell it is for
  logging.
- The silent case is the more serious half: an unreadable source that keeps an active generation is
  reported exactly like a healthy skip, so a corrupted crawl artifact cannot be distinguished from a
  normal rerun in `/opt/llm/logs/chunk.log`.
- Returning the generation id from `_generation_is_active` also serves
  `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md`: the "generation ... is already
  active" log at `chunk_splitter.py:539-543` and this skip line would then report the same identifier.

## Implementation Intent
Small, behavior-preserving restructuring of `process_file`'s skip branch:
1. Let the skip decision report *what* it found - return the generation id (or `None`) from
   `_generation_is_active` instead of a bare `bool`, and log the skip with `stem` and `generation_id`.
2. Drop the `_read_source_data` call from the skip branch entirely.
3. Log at `INFO` when the source is unreadable on this branch, so a skip that hides a read failure is
   distinguishable from a normal skip.
If the owner requires `url` to stay on the skip record, the alternative is to keep the parse and log the
read failure explicitly; that keeps the cost and must be stated as an accepted trade-off rather than
left implicit.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_splitter.py` (`:281-293` skip branch, `:327-337` `_generation_is_active`)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestRunAllAndMainExitStatus` `:1853-1976`,
  `_CaptureHandler` `:1726`)

## Required Changes
- Remove the `_read_source_data` call from the skip branch (`:287-292`).
- Have the active-generation check surface the generation id it already read, and use it in the skip
  record together with the stem.
- Add a log line for the case where the skip branch would previously have produced no output.
- Keep the `force=False` skip semantics and the return value `0` exactly as they are.

## Constraints
- `tests/rag/ingestion/test_chunk_splitter.py:1893-1901` and `:2107` lock the skip *classification*
  (`result.skipped == 1`); those must pass unchanged.
- `_generation_is_active` is also called from `_write_chunk_files` (`:541`) inside an id comparison; its
  new return type must keep that call site correct and must not weaken `validate_generation`
  (`pipeline_utils.py:399-435`).
- No chunk file, manifest, or pointer behavior may change: this issue touches logging and one helper's
  return type only.

## Acceptance Criteria
- The skip branch performs no source-file read.
- A skip record names the source and its active generation id, and a skip caused by an unreadable source
  produces its own log line.
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` passes with no expectation edits, and
  `uv run mypy scripts` stays green.

## Testing Expectations
- Add one test using the existing `_CaptureHandler` (`tests/rag/ingestion/test_chunk_splitter.py:1726`):
  a source with an active valid generation is re-run with `force=False` and the captured records contain a
  skip record naming the stem and generation id, and no additional records.
- Add one test where the source file exists but is unreadable (invalid JSON) while its generation is
  active, asserting the run still classifies it as skipped *and* logs the read failure.
- Keep `TestRunAllAndMainExitStatus` (`:1853-1976`) unchanged as the classification regression net.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (`:33` skip rule) should state what a skip
  record identifies (source and generation), in intent terms.
- `docs/21_rag/rag_05_03-logging.md` needs a note only if the owner adds a field contract for the skip
  record; the existing contract at `:38-45` is for the discard record and stays as-is.

## Out of Scope
- The cost of `validate_generation` on the skip path, which is documented intended behavior
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:33`).
- Classifying `process_file`'s "source file missing" case (`:283-285`) separately from `skipped` in
  `ChunkRunResult`; recorded as a question below, not a change here.
- The discard-record field contract and the formatter limitation
  (`docs/21_rag/rag_05_03-logging.md:46-50`).

## Dependencies
- Related: `issues/20261215-004507_chunkrev007_chunk-metadata-key-duplication.md` (the same
  already-active decision and its identifier).

## Unresolved Questions
- 不明: is `url` expected on the skip record by any log consumer (dashboard or `scripts/rag/rag_maintenance_service.py`
  log parsing)? No consumer was found in the repository; the assumption is that none exists.
- 不明: should a source whose generation is active but whose crawl artifact is unreadable be counted as
  `skipped` or as `failed` in `ChunkRunResult`, which today changes the CLI exit status
  (`chunk_splitter.py:677`)?

## AI Implementation Instruction
Restructure the skip branch and one helper's return type only. Do not change skip classification, exit
status, or any written artifact. Prove with a captured-log test that the skip no longer reads the source.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004508
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
