# Express the English sentence-path separator length as len(sep)

## Priority
Low

## Summary

`_split_sentences_en` sizes its accumulation with `len(buf) + len(s) + 1` while joining with a space, whereas the sibling `fits` callbacks switched to `len(sep)` in the chunkrev003 sweep; it is the fourth expression of that quantity and the only one still using the `+ 1` literal.

## Background

`scripts/rag/ingestion/chunk_english.py`: the sentence-splitting loop tests `len(buf) + len(s) + 1 <= self._settings.max_chunk`; the `accumulate_items` fits callback in the same module uses `len(buf) + len(item) + len(sep) <= self._settings.max_chunk`. `plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` enumerated three callback-set expressions of this quantity; the sentence-splitting loop sits outside that enumeration. Behavior is identical today because the separator is one character.

## Problem

Localized duplication: a separator change in the sentence path would silently desync the size test from the join.

## Reason for Change

Complete the chunkrev003 convention at the one surviving site rather than introduce new design.

## Implementation Intent

Bind one separator constant in `_split_sentences_en` and use `len(sep)` in the size test, matching the callback-set convention.

## Target Files or Areas

- `scripts/rag/ingestion/chunk_english.py` (`_split_sentences_en`)

## Required Changes

- No `+ 1` size literal remains in the English path.

## Constraints

- Behavior-preserving; `TestEnglishSentenceSplitRule` must stay green.
- Do not widen the change to other modules.

## Acceptance Criteria

- The module expresses the quantity through one separator value.

## Testing Expectations

Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` (`TestEnglishSentenceSplitRule`). No full-suite run.

## Documentation Impact

None expected.

## Out of Scope

Chunkrev004's deliberate second-rule design (the English sentence rule stays a distinct rule; only its arithmetic is re-expressed).

## Dependencies

- `issues/done/20261215-004503_chunkrev003_accumulate-unused-parameters.md` and `plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` (landed) — the sweep whose convention this completes.

## Unresolved Questions

- None.

## AI Implementation Instruction

One constant plus one expression change.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-052003
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`
