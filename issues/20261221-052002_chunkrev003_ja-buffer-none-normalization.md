# Normalize the Japanese buffer tail to None in every flush site

## Priority
Low

## Summary

In the Japanese merge, `short_tail`, `place_oversized`, and `finalize_buffer` all flush with `buf[1] or None`, but `emit_and_overlap` appends `(buf[0], buf[1])` verbatim, so an empty normalized buffer becomes `""` instead of `None` on the emit path and the pair contract is repaired only later at the payload boundary.

## Background

`scripts/rag/ingestion/chunk_japanese.py`: three flush sites use `buf[1] or None`; `emit_and_overlap` uses `result.append((buf[0], buf[1]))`. `append_item` then turns two `None` normalized values into `""` (`(prev_norm + sep + item_norm).strip()`), and the empty string is absorbed downstream only by `ChunkSplitter._build_chunk_payload` writing `"normalized_content": norm_content or None`. The pair contract — empty normalized result is `None` — is stated in `_split_into_ja_sentences` and `_merge_ja_sentence_pairs` docstrings.

## Problem

No observable output defect today, but a future caller of `_merge_ja_sentence_pairs` that trusts the documented `str | None` shape receives `""` for a stop-word-only merged buffer.

## Reason for Change

An internal invariant stated in docstrings should hold at every production site inside the module that states it.

## Implementation Intent

Use `buf[1] or None` in `emit_and_overlap` to match the other three flush sites; or, if the owners prefer the internal shape to be plain `str`, state that in the docstrings and keep the coercion solely at the payload boundary.

## Target Files or Areas

- `scripts/rag/ingestion/chunk_japanese.py` (`emit_and_overlap`, docstrings)

## Required Changes

- Either all four flush sites normalize identically, or the docstrings state the single coercion point.

## Constraints

- Stored output unchanged (`_build_chunk_payload` keeps its `or None`).
- Behavior-preserving either way.

## Acceptance Criteria

- Consistency achieved without output change; existing chunk tests stay green.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` and `test_chunk_utils.py`. No new test required unless behavior shifts.

## Documentation Impact

None expected.

## Out of Scope

The normalized-token integrity of overlap tails (see the review record's Needs confirmation); payload schema.

## Dependencies

- `plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` (landed) — the callback-shape work this consistency fix follows.

## Unresolved Questions

- None.

## AI Implementation Instruction

One-line consistency change plus, if chosen, a docstring sentence.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-052002
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`
