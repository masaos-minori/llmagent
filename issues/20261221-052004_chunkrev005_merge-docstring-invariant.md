# Qualify merge_text_items' size invariant with its short-tail exemption

## Priority
Low

## Summary

`merge_text_items`' docstring states it accumulates chunks satisfying `min_chunk <= len <= max_chunk`, but its own `finalize_buffer` merges a sub-`min_chunk` tail into the last chunk, which can produce a chunk exceeding `max_chunk`. The chunking doc already records the exemption; only the helper's docstring claims the hard bound.

## Background

`scripts/rag/ingestion/chunk_utils.py` `merge_text_items` docstring: "Accumulate items into chunks satisfying min_chunk <= len <= max_chunk." A reproduction (`min_chunk=10`, `max_chunk=18`, separator `"\n\n"`, blocks 5/30/5) yields chunks of 18 and 19 characters. `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` explicitly documents the merged-short-tail exemption ("that merged chunk can exceed `max_chunk` (the same rule as `merge_text_items`)"), so the docs page is correct and the docstring is not.

## Problem

A caller reading the helper's contract can assume an upper bound the helper does not provide.

## Reason for Change

The doc/code disagreement is confined to the function docstring; correcting it aligns the contract text with both the implementation and the docs page.

## Implementation Intent

Qualify the docstring's first sentence with the short-tail merge exemption and point to the documented exemption instead of restating an absolute invariant.

## Target Files or Areas

- `scripts/rag/ingestion/chunk_utils.py` (`merge_text_items` docstring)

## Required Changes

- The docstring states the bound as the general rule with the short-tail merge exemption.

## Constraints

- No behavior change; docstring-only.
- The docs page wording (already correct) is not edited.

## Acceptance Criteria

- The docstring no longer asserts an invariant its finalize callback breaks.

## Testing Expectations

None (docstring-only).

## Documentation Impact

The docstring itself. No docs page change.

## Out of Scope

The character-total accounting of the code path (`issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md`) — the reproduction is shared but the defects are distinct.

## Dependencies

- `issues/done/20261119-112022_ragcrv010_chunking-docs-max-chunk.md` (landed) — the docs-side record of the exemption the docstring must reference.

## Unresolved Questions

- None.

## AI Implementation Instruction

One docstring sentence.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-052004
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`
