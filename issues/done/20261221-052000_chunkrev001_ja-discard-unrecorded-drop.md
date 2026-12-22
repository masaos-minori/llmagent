# Record the Japanese final-buffer drop in the discard counters

## Priority
Medium

## Summary

`finalize_buffer` in the Japanese merge drops a non-empty short buffer when no chunk exists yet, without calling `_record_discard` — the only chunk path with an unrecorded drop — so a Japanese source shorter than `min_chunk` produces zero chunk files and zero trace, and the chunking doc states the Japanese path never drops.

## Background

`scripts/rag/ingestion/chunk_japanese.py` `finalize_buffer` keeps the buffer when `len(buf[0]) >= self._settings.min_chunk`, merges it into the last chunk when `result` is non-empty, and otherwise returns with neither emission nor a discard record. `rg "_record_discard" scripts/rag/ingestion/chunk_japanese.py` finds no call site, while `ChunkEnglishMixin._chunk_english` and `ChunkSplitter._chunk_markdown_by_heading` each record their drops. A reproduction (throwaway script, `min_chunk=50`, `max_chunk=100`): `_chunk_japanese` on a one-sentence text returns `[]` with `discarded_count == 0` and `discarded_chars == 0`. `ChunkSplitter.process_file` logs the discard summary only when `self._discarded_count > 0`, so the run reports the file as processed with no chunks and no discard line. `TestDiscardLogging` covers the `en`, markdown, and code inputs, not `ja`. `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states short chunks are "retained by the Japanese merge" — true only when at least one chunk already exists.

## Problem

Silent content loss for short Japanese sources is indistinguishable from a healthy run: the per-file discard counters introduced to make size-rule drops auditable under-report one of the four chunk paths, and the docs assert the opposite of the empty-`result` behavior.

## Reason for Change

Chunkrev009 established that `ChunkSplitter` owns the counters and every path records its drops; the Japanese finalize path is the remaining unrecorded site, and the chunkrev009 plan's open question `UNK-02` (whether the Japanese path needs its own discard vocabulary) awaits exactly this evidence.

## Implementation Intent

Record the finalized short buffer through the host hook (`self._record_discard(1, len(buf[0]))`) in the empty-`result` branch, add a `ja` case to `TestDiscardLogging` and the `TestDiscardOwnership` boundary tests, and correct the doc's size-rule paragraph to state the drop case. Fold the vocabulary choice into `UNK-02` of `plans/done/20261217-190018_chunkrev009_discard-counter-ownership.md` rather than opening a new vocabulary.

## Target Files or Areas

- `scripts/rag/ingestion/chunk_japanese.py` (`finalize_buffer`)
- `scripts/rag/ingestion/chunk_splitter.py` (`_record_discard`, `process_file` log gate, reference)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestDiscardLogging`, `TestDiscardOwnership`)
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

## Required Changes

- A Japanese input whose whole text is under `min_chunk` increments `discarded_count`/`discarded_chars` and appears in the discard log line.
- `TestDiscardLogging` gains a `ja` case; the ownership test pins the Japanese path.
- The doc states the drop-when-no-chunk-exists case.

## Constraints

- The short-tail merge-into-last-chunk rule (documented, `TestJapaneseMergeRetention`) unchanged.
- Counter ownership stays in `ChunkSplitter` (chunkrev009 landed); the mixin only calls the hook.
- Whether the signal reuses the existing `below_min_chunk` wording or gets a distinct no-chunk reason is the `UNK-02` owner decision — see Unresolved Questions.

## Acceptance Criteria

- The reproduction case yields a recorded discard and a log line.
- `tests/rag/ingestion/test_chunk_splitter.py` stays green with the new `ja` cases.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py`. No full-suite run.

## Documentation Impact

`rag_02_03` size-rule paragraph gains the Japanese drop case; `UNK-02` in the chunkrev009 plan gets closed with the chosen wording.

## Out of Scope

The approximate item count on the code path (explicitly out of scope in the chunkrev009 plan); `issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md` owns the code path's character total.

## Dependencies

- `issues/done/20261215-004509_chunkrev009_discard-counter-ownership.md` and `plans/done/20261217-190018_chunkrev009_discard-counter-ownership.md` (landed; `UNK-02` open) — the ownership contract and the open vocabulary question this issue feeds.
- `issues/done/20261119-112016_ragcrv004_silent-chunk-discard-logging.md` (landed) — the discard-audit feature whose coverage gap this closes.

## Unresolved Questions

- Report the drop under the existing `below_min_chunk` discard vocabulary or as a distinct no-chunk-produced reason (`Needs confirmation`, the `UNK-02` owner decision; the accounting fix lands either way).

## AI Implementation Instruction

One hook call in the empty-`result` branch plus tests and one doc sentence; do not change merge behavior.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-052000
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`
