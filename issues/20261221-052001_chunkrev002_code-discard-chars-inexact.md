# Fix or restate the code path's exact-character-total claim

## Priority
Medium

## Summary

`_chunk_code` computes `discarded_chars` as `sum(len(block)) - sum(len(chunk))`, but the merge branch inserts separator characters into the kept chunks, so the diff under-counts the dropped characters by the inserted separator total — contradicting its own comment and `_approx_discarded_block_count`'s docstring that "the character total (discarded_chars) is exact".

## Background

`scripts/rag/ingestion/chunk_splitter.py` `_chunk_code` records `self._record_discard(..., sum(len(b) for b in blocks) - sum(len(c) for c in chunks))` under the comment "The character total is exact; the item ...". A reproduction (throwaway script, `min_chunk=10`, `max_chunk=18`, separator `"\n\n"`, blocks of 5, 30, 5 chars): `chunk_utils.merge_text_items` returns chunks of 18 and 19 characters — 5 characters were dropped — while the recorded `discarded_chars` is 3, because the merged chunk embedded a 2-character separator. The recorded value can even turn non-positive and suppress the whole discard log line via `process_file`'s `discarded_count > 0` gate.

## Problem

The discard metric introduced to make size-rule drops auditable is biased downward on the code path — the path with the most merging — so operators comparing `discarded_chars` against inputs get systematically low numbers.

## Reason for Change

`ragcrv004` introduced the counters specifically as an audit metric; a claim of exactness that the merge arithmetic breaks is the failure mode the claim exists to prevent.

## Implementation Intent

Either compute the character total from the dropped items themselves — the `merge_text_items` finalize path already knows which items it discarded, so pass that information back — or restate the docstring and comment to say the total is net of inserted separators and report the insertion count alongside it. Add a regression test asserting `discarded_chars` equals the dropped block length for a merge-plus-drop sequence.

## Target Files or Areas

- `scripts/rag/ingestion/chunk_splitter.py` (`_chunk_code`, `_approx_discarded_block_count`)
- `scripts/rag/ingestion/chunk_utils.py` (`merge_text_items`, under the dropped-items route)
- `tests/rag/ingestion/test_chunk_splitter.py`

## Required Changes

- `discarded_chars` on a merge-plus-drop code sequence equals the true dropped character count, or the docstring states the net-of-separators semantics and the code reports separator insertions.
- A test pins the arithmetic for the blocks-5/30/5 case (or equivalent).

## Constraints

- The approximate discarded-item count stays approximate (explicitly out of scope in the chunkrev009 plan).
- `merge_text_items` behavior itself is settled (ragcrv005/ragcrv006 landed); the fix adjusts accounting or wording, not merging.
- Log-line gating (`discarded_count > 0`) unchanged; the count value is what must be truthful.

## Acceptance Criteria

- The reproduction case records 5 (dropped chars), or the docs/docstrings state the net semantics and a test pins both totals.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py`. No full-suite run.

## Documentation Impact

`rag_02_03` discard-accounting wording must match the chosen semantics.

## Out of Scope

The Japanese unrecorded drop (`issues/20261221-052000_chunkrev001_ja-discard-unrecorded-drop.md`); separator policy design.

## Dependencies

- `issues/done/20261119-112016_ragcrv004_silent-chunk-discard-logging.md` and `plans/done/20261119-164553_ragcrv004_silent-chunk-discard-logging.md` (landed) — the audit metric this corrects.
- `plans/done/20261217-190018_chunkrev009_discard-counter-ownership.md` (landed) — its Out-of-Scope note accepts the approximate item count, not a false exactness claim.

## Unresolved Questions

- Dropped-items accounting vs net-of-separators restatement is a route choice (`Needs confirmation`, owner decision recorded by this issue); the review prefers exact accounting.

## AI Implementation Instruction

If choosing the accounting route, surface the dropped-item characters from `merge_text_items` rather than reconstructing them in `_chunk_code` from chunk lengths.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-052001
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_utils.py`
