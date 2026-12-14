# accumulate_items takes size parameters its loop never reads

## Priority
Medium

## Summary
`accumulate_items` in `scripts/rag/ingestion/chunk_utils.py` declares `sep`, `min_chunk`, `max_chunk`,
and `chunk_overlap` as positional parameters, but its loop body uses none of them: every decision is
made by the eight callbacks, which read the values from the calling object's own settings. Remove the
unused parameters (and the unused `sep` of `_split_overlong`) so the shared loop's signature states
only what it actually consumes.

## Background
`accumulate_items` was introduced to stop the three chunking paths (code, English, Japanese) from each
re-encoding the same greedy min/max/overlap accumulation. Its docstring
(`chunk_utils.py:39-53`) states the design: one loop, per-path behavior expressed as callbacks, and
byte-identical output. The positional size parameters are a leftover of that extraction: the callbacks
close over `self._settings` instead of receiving them.

## Problem
- `chunk_utils.py:22-38` declares `sep`, `min_chunk`, `max_chunk`, `chunk_overlap` positionally; the
  body (`:54-70`) calls only the callbacks and never mentions those four names.
- `chunk_english.py:56-85` and the Japanese callback set read `self._settings.max_chunk`,
  `self._settings.min_chunk`, and `self._settings.chunk_overlap` directly, then pass the same three
  values again as positional arguments at `chunk_english.py:88-93` and `chunk_japanese.py:193`.
- The values can therefore disagree with what the loop enforces, and the signature hides it.
  `tests/rag/ingestion/test_chunk_utils.py:470-479` passes `10, 12, 0` positionally to a path whose
  callbacks are built from `(10, 12, 0)` by a helper; nothing in the signature or the type checker
  would notice a different pair.
- `sep` is the sharpest case: `accumulate_items` is given `"\n"` (`chunk_english.py:89`), the callbacks
  hardcode `"\n"` in `append_item` (`:59`) and the separator's length as the literal `+ 1` in `fits`
  (`:57`), while `merge_text_items` computes the same quantity as `len(sep)` (`:114`). Three call
  styles for one quantity.
- `_split_overlong(item, sep, max_chunk)` (`chunk_utils.py:73-95`) has the same shape: `sep` is never
  read in the body.
- Static tooling does not see this today. `uv run ruff check --select ARG scripts/rag/ingestion/`
  (run 2026-12-15) reports 13 `ARG001` findings in the chunk allocation (9 in `chunk_utils.py`, 4 in
  `chunk_english.py`), but `ARG` is not in the project's select set (`pyproject.toml`,
  `[tool.ruff.lint] select = ["E", "W", "F", "I", "UP", "BLE001"]`), so CI never reports them.

## Reason for Change
- A parameter that is accepted and ignored is a contract lie: the reader of
  `accumulate_items(items, sep, min_chunk, max_chunk, chunk_overlap, ...)` reasonably concludes the
  loop enforces those numbers, when in fact only the callbacks do.
- The four unused parameters are also the reason the callbacks need closures at all: three call sites
  build 24 nested closures each time they chunk a document, and 12 of the values they capture are
  already available at the call site as arguments.
- Removing them makes the next change to the accumulation rules (the subject of
  `issues/20261215-004504_chunkrev004_english-loop-duplication.md`) smaller: the loop's real inputs
  become visible in one signature instead of being spread across a positional block and closure
  captures.

## Implementation Intent
Behavior-preserving signature cleanup. Drop `sep`, `min_chunk`, `max_chunk`, and `chunk_overlap` from
`accumulate_items` and from `_split_overlong`, and update the three production call sites and the test
call sites to match. Do not change any callback body, callback order, or callback name: output bytes
must be identical. If the maintainers prefer to keep the values in the shared signature, the
alternative is to pass them *into* the callbacks instead of letting them be captured, which is a larger
change touching all 24 callback definitions; that option is explicitly out of scope here and must be
chosen before implementation if wanted.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_utils.py` (`:22-70` `accumulate_items`, `:73-95` `_split_overlong`)
- `scripts/rag/ingestion/chunk_english.py` (`:48-103`)
- `scripts/rag/ingestion/chunk_japanese.py` (`:102-208`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:422-459` code path through `merge_text_items`)
- `tests/rag/ingestion/test_chunk_utils.py` (`:177-270`, `:460-493`)

## Required Changes
- Remove the four unused positional parameters from `accumulate_items` and one from `_split_overlong`.
- Update the three production call sites (`chunk_english.py:88`, `chunk_japanese.py:193`,
  `chunk_utils.py:151`) and the six `accumulate_items` test call sites.
- Keep `merge_text_items`'s own signature unchanged: it uses all four values inside its callbacks
  (`chunk_utils.py:113-149`), and `chunk_splitter.py:425-430` calls it positionally with the code
  separator `"\n\n"` - the one path where the separator's length is not 1, which is why
  `chunk_utils.py:114` uses `len(sep)` instead of a literal.
- Replace the `+ 1` separator-length literals in the English callbacks with the separator the same
  callback set already uses for joining, so one quantity has one expression.

## Constraints
- Output must stay byte-identical: the generation id is a hash of the chunk triples
  (`scripts/rag/ingestion/pipeline_utils.py:115-127`), so any content change would replace every active
  chunk generation and re-ingest the documents.
- `accumulate_items` is a package-internal helper, not a public API: its only importers are
  `chunk_english.py`, `chunk_japanese.py`, and `chunk_utils.py` itself (`rg -n "accumulate_items" scripts`
  returns those three plus tests), so no external caller breaks.
- Do not enable `ARG` in the ruff select set as part of this issue: `uv run ruff check --select ARG
  scripts` reports 107 findings repo-wide, which is a separate decision.

## Acceptance Criteria
- `accumulate_items` and `_split_overlong` contain no parameter that their body does not read.
- `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py` reports no `ARG001` finding for
  those two functions.
- Chunk output bytes for a fixed corpus are unchanged; the whole chunk suite passes without any
  assertion edit.
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, and `uv run python tools/check_module_size.py`
  stay green.

## Testing Expectations
- The existing suite is the regression net: `tests/rag/ingestion/test_chunk_utils.py`
  (`TestAccumulateItemsBranches` at `:177`, the pair-callback tests at `:460-493`) and
  `tests/rag/ingestion/test_chunk_splitter.py` (`TestEnglishMarkdownCharacterization` `:1500`,
  `TestJapaneseMarkdownChunking` `:1552`, `TestJapaneseMergeRegression` `:445`) must pass with only call
  rewritings, no expectation edits.
- `TestTokenizerIndependence` (`tests/rag/ingestion/test_chunk_splitter.py:2043`) and
  `TestJapaneseChunkOverlap` (`:304`) confirm the overlap behavior the callbacks own did not move into
  the loop.

## Documentation Impact
- No behavior or configuration change, so no user-facing documentation change.
- The `accumulate_items` docstring must drop any wording that implies the loop enforces the removed
  numbers, and must keep naming the callback axes it does own.

## Out of Scope
- Changing any accumulation rule (`min_chunk`, `max_chunk`, `chunk_overlap` semantics) or the callback
  set's shape.
- The English sentence loop that does not use `accumulate_items` at all:
  `issues/20261215-004504_chunkrev004_english-loop-duplication.md`.
- Enabling ruff `ARG` rules across `scripts/`.

## Dependencies
- Related: `issues/20261215-004504_chunkrev004_english-loop-duplication.md` (same helper, opposite
  problem) and `issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md` (module placement,
  which would move this signature).

## Unresolved Questions
- 不明: whether the maintainers want the shared loop to *own* the size limits (callbacks receive them)
  rather than the callbacks capturing them. That choice changes the shape of all 24 callbacks and is a
  design decision, not a cleanup.
- 不明: whether the `+ 1` in `chunk_english.py:57` is intentionally the length of `"\n"` or a
  leftover from an earlier space-separated implementation. Behavior today is identical either way.

## AI Implementation Instruction
Delete unused parameters and their positional arguments only; do not touch callback bodies, order, or
names. Verify byte-identical chunk output and that no test expectation changed - if an assertion needs
editing, the change is no longer behavior-preserving and must stop.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004503
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_utils.py`
