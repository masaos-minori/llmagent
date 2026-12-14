# Discard counters are declared in the English mixin but reset and read by the orchestrator

## Priority
Medium

## Summary
`_discarded_count` and `_discarded_chars` are declared as class attributes of `ChunkEnglishMixin`
(`scripts/rag/ingestion/chunk_english.py:29-30`), incremented in three places across two modules, reset
only inside `ChunkSplitter._build_chunk_list` (`scripts/rag/ingestion/chunk_splitter.py:478-479`), and
read only by `ChunkSplitter.process_file` (`:309-324`). Move the accumulator to the module that owns its
lifetime, and record that the code path's count is an approximation the documentation does not mention.

## Background
The per-file discard accounting exists to make size-rule discards observable instead of silent
(`docs/21_rag/rag_05_03-logging.md:34-45`, recorded as `ragcrv004` in
`tests/rag/ingestion/test_chunk_splitter.py:1738`). The counters were introduced with the English mixin
during the chunking extraction and stayed there while the reset and reporting moved into the splitter.

## Problem
- Declaration and ownership disagree: `chunk_english.py:29-30` declares them;
  `chunk_english.py:44-45` (English post-filter), `chunk_splitter.py:410-411` (heading), and
  `chunk_splitter.py:438-439` (code) increment them; `chunk_splitter.py:478-479` resets them;
  `chunk_splitter.py:309-324` reads them. `ChunkEnglishMixin` contributes 1 of 4 writers and 0 of the
  2 readers.
- `ChunkJapaneseMixin` does not declare them at all. `ChunkSplitter` only has the attributes because it
  inherits `ChunkEnglishMixin`, so the Japanese path's "retain instead of discard" rule
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41`) is expressible only by *not* touching
  an attribute borrowed from a sibling mixin. `_make_ja_mixin`
  (`tests/rag/ingestion/test_chunk_splitter.py:280-296`) builds a bare `ChunkJapaneseMixin()`: that
  instance has no discard accumulator of its own.
- The class-level default exists to support a test harness that no longer exists. The comment at
  `chunk_english.py:24-28` justifies initializing the counters at class level "so a direct chunker call
  on an `object.__new__` splitter never raises AttributeError before the first reset", but
  `rg -n "object\.__new__" tests/rag` finds only two docstrings that say the opposite
  (`tests/rag/ingestion/test_chunk_splitter.py:84` "Build a real ChunkSplitter (no `object.__new__`)" and
  `:282` "ragcrv006: no `object.__new__`"). The stated reason is stale, and it is the only thing keeping
  the declaration in the mixin.
- The reset is coupled to one call path. `_chunk_code` increments the counters
  (`chunk_splitter.py:438-439`), and `TestCodeChunkSizeBound`
  (`tests/rag/ingestion/test_chunk_splitter.py:268-274`) calls `splitter._chunk_code(code)` directly,
  which skips the reset at `:478-479`. Direct calls therefore accumulate across calls in one instance;
  nothing in the code or the type marks the counters as "only valid between `_build_chunk_list` and
  `process_file`".
- The code path's count is approximate by design: `chunk_splitter.py:438-439` adds
  `_approx_discarded_block_count(...)`, whose own docstring (`:443-459`) calls it "Best-effort count",
  and the inline comment at `:431-433` says the character total is exact while the item count is not.
  `docs/21_rag/rag_05_03-logging.md:43` documents the field as `discarded_count` with no such caveat, so
  an operator reading `discarded 2` from a code-heavy source has no way to know the number is estimated.
- The English mixin's discard is measured on a *derived* string: `chunk_english.py:44-45` counts
  `len(stripped)` after stopword filtering, while the heading path counts `len(section)` of the raw text
  (`chunk_splitter.py:411`). The docs state this basis once, in prose
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41`: "measured on the **post-filter
  (stopword-stripped) string length**"), but the accumulator carries one number built from two bases
  without saying so at the point of aggregation (`chunk_splitter.py:313-323`).

## Reason for Change
- State that is reset and reported by one module should be declared there. The current shape forces
  `ChunkSplitter`'s data model to be spread across two mixin modules, and it is the reason the Japanese
  path has no discard vocabulary of its own.
- The hidden reset contract is a test-correctness hazard: a future test that calls `_chunk_markdown_by_heading`
  or `_chunk_code` directly and then asserts `TestDiscardLogging`-style numbers will pass or fail
  depending on what earlier calls left in the same instance.
- The approximate count is already documented in the code but not in the operator-facing page, which is
  the direction this project's documentation rules prefer the opposite of.

## Implementation Intent
Move the accumulator to its owner without changing reported numbers.
1. Declare `_discarded_count` and `_discarded_chars` on `ChunkSplitter` (the module that resets and
   reports them), remove them from `ChunkEnglishMixin`, and keep the increment sites as they are.
2. Make the lifetime explicit instead of implied: reset at the start of `process_file` (or return a small
   per-file accumulator value object from `_build_chunk_list`) so a direct call to a chunker cannot
   inherit another call's totals.
3. Note in `docs/21_rag/rag_05_03-logging.md` that `discarded_count` is approximate for the code path
   while `discarded_chars` is exact, and that the measurement basis differs between the English and
   heading paths.
Option 2's value-object variant is the cleaner long-term shape (no cross-method mutable state) but it
touches every increment site; if the owner prefers the minimal change, do step 1 plus an explicit reset
and record the value object as a later step.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_english.py` (`:24-46`)
- `scripts/rag/ingestion/chunk_splitter.py` (`:309-324`, `:408-411`, `:422-459`, `:471-509`)
- `scripts/rag/ingestion/chunk_japanese.py` (no current use; ownership consequence)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestDiscardLogging` `:1737-1852`,
  `TestCodeChunkSizeBound` `:267-274`)
- `docs/21_rag/rag_05_03-logging.md` (`:34-45`)

## Required Changes
- Declare the two counters on `ChunkSplitter` and remove the declarations from `ChunkEnglishMixin`.
- Make the accumulator's reset independent of which chunker method a caller enters through.
- Document the approximation and the two measurement bases in the logging page.

## Constraints
- The reported numbers must not change: `TestDiscardLogging` (`tests/rag/ingestion/test_chunk_splitter.py:1737-1852`)
  asserts exact `discarded_count`/`discarded_chars` values and the level selection rule
  (`chunk_splitter.py:310`), and those assertions must pass unmodified.
- `docs/21_rag/rag_05_03-logging.md:46-50` records that `extra=` fields are not yet written to the JSON
  line; this issue must not claim those fields are searchable in the JSON log.
- Do not change the discard rules themselves (what counts as below `min_chunk`), and do not make the code
  path's count exact: `chunk_splitter.py:431-433` explains why the exact item count is not derivable
  from the merge output.

## Acceptance Criteria
- `rg -n "_discarded_count: int|_discarded_chars: int" scripts/rag/ingestion/chunk_english.py` returns
  nothing, and the declarations exist in `chunk_splitter.py`.
- A chunker method called directly cannot report another call's discard totals (proved by a test).
- `docs/21_rag/rag_05_03-logging.md` states the approximation and the differing measurement basis.
- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` and `uv run mypy scripts` stay green.

## Testing Expectations
- Keep `TestDiscardLogging` (`:1737-1852`) unchanged as the numeric regression net.
- Add one test that calls `splitter._chunk_code` twice on the same instance and asserts the second call's
  discard accounting is independent of the first (or that the accumulator is reset at the documented
  boundary), which is currently untested.
- Keep `TestCodeChunkSizeBound` (`:267-274`) unchanged: it is the direct-call case that the new
  independence must cover.

## Documentation Impact
- `docs/21_rag/rag_05_03-logging.md`: state that `discarded_count` is approximate for the code path, that
  `discarded_chars` is exact, and that the size-rule measurement basis is post-filter length for English
  and raw length for the heading path. Keep it as field semantics, not a code walkthrough.
- No configuration or operational change.

## Out of Scope
- Changing what is counted as a discard, or making the code path's item count exact.
- Making `extra=` structured fields appear in the JSON log line
  (`docs/21_rag/rag_05_03-logging.md:46-50`), which is a shared formatter concern.
- The English sentence path's non-participation in discard counting, covered by
  `issues/20261215-004504_chunkrev004_english-loop-duplication.md`.

## Dependencies
- Related: `issues/20261215-004504_chunkrev004_english-loop-duplication.md` (the sentence path never
  counts) and `issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md` (moving the mixins
  would move these attributes again).

## Unresolved Questions
- 不明: should the accumulator become a per-file value object returned by `_build_chunk_list` (no
  cross-method mutable state at all), or stay instance state with an explicit reset? The value object is
  cleaner but touches every increment site.
- 不明: whether the Japanese path should get its own discard vocabulary now that the docs describe its
  retention rule as a deliberate difference.

## AI Implementation Instruction
Move two attribute declarations and make one reset boundary explicit. Do not change any counted number,
any log level, or any discard rule. Prove numeric stability by running `TestDiscardLogging` unchanged.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004509
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_05_03-logging.md`
