# English sentence splitting re-implements the accumulation loop the shared helper claims to own

## Priority
Medium

## Summary
`accumulate_items` documents itself as the place where "no path re-implements the loop", but
`ChunkEnglishMixin._split_sentences_en` in `scripts/rag/ingestion/chunk_english.py` carries its own
greedy accumulate/emit/finalize loop, with rules that differ from the shared one: no `chunk_overlap`, no
`min_chunk` rule, and oversized sentences kept whole. Either the loop becomes one, or the claim and the
per-path overlap documentation state that the sentence path is a deliberately different rule.

## Background
The chunking refactor (recorded in `chunk_utils.py:39-53`) consolidated three chunkers into one
accumulation loop with per-path callbacks. The English mixin kept two paths: `_merge_paragraphs_en`
(`:48-103`), which delegates, and `_split_sentences_en` (`:105-119`), which does not. The second is used
as the oversized-paragraph strategy (`chunk_english.py:63-64`), so it is reachable in normal runs, not
dead code.

## Problem
- `chunk_utils.py:41-45`: "Three chunkers (code, English, Japanese) previously encoded the same
  min/max/overlap intent ... so no path re-implements the loop". `chunk_english.py:105-119` is a fourth
  loop: `for s in sentences: if len(buf) + len(s) + 1 <= max_chunk: buf = ... else: if buf:
  chunks.append(buf); buf = s` followed by a final `chunks.append(buf)`.
- The rules are not equivalent to the shared loop:
  - no overlap: `start_next_buf` is never called, so sentence pieces carry no `chunk_overlap` tail,
    while the paragraph path of the same document does (`chunk_english.py:77-80`).
  - no `min_chunk` rule: a short trailing buffer is appended unconditionally (`:117-118`), while the
    paragraph path's `finalize_buffer` (`:84-86`) and the heading path (`chunk_splitter.py:408-411`)
    discard short tails and count them in `_discarded_count`.
  - oversized items are kept whole (`:106` docstring: "Oversized sentences are kept as-is"), so a
    single sentence longer than `max_chunk` passes through - the code path instead hard-cuts at
    `max_chunk` (`chunk_utils.py:85-94`).
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` states the overlap rule as a
  blanket: "`chunk_overlap` prepends that many trailing characters of the previous chunk to the next".
  For an English document whose paragraph exceeded `max_chunk`, the sentence-derived chunks carry none.
- Two loops in one mixin means the English path has two definitions of "a chunk", and the one that fires
  depends on paragraph length rather than on an explicit rule.

## Reason for Change
- The abstraction's stated guarantee is currently false, and a false guarantee in a docstring is worse
  than no guarantee: the next contributor reads `accumulate_items` as the only accumulation site.
- 不明 (recorded below) aside, the *documentation* divergence is actionable without touching behavior:
  the docs promise overlap on a path that does not produce it, which is what an operator configuring
  `chunk_overlap` will believe.
- The size-rule divergence also matters for the discard accounting reviewed in
  `issues/20261215-004509_chunkrev009_discard-counter-ownership.md`: the sentence path never counts a
  short tail as discarded, so a run that discards through it reports `discarded 0` while content was
  dropped by a different rule.

## Implementation Intent
Two options, decided by the owner before implementation:
1. Documentation-and-claim option (lower risk, no byte change): narrow the `accumulate_items` docstring
   to the paths it actually owns, state in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
   that `chunk_overlap` applies to the paragraph and Japanese merge paths and not to sentence-derived
   chunks, and name the sentence rule's three deviations in `_split_sentences_en`'s docstring.
2. Consolidation option (behavior-sensitive): express the sentence path as callbacks of
   `accumulate_items` (`fits` = `len(buf) + len(s) + 1 <= max_chunk`, `should_emit` = `bool(buf)`,
   `finalize_buffer` = append unconditionally, `segment_oversized` = `None` so sentences are never
   re-split). This must be proven byte-identical against the characterization tests before it is
   accepted; if it is not identical, it is a behavior change and requires the owner's approval.
Option 2 is not the default recommendation: the sentence rule is small and genuinely different, so
forcing it into the callback shape risks abstraction for its own sake.

## Target Files or Areas
- `scripts/rag/ingestion/chunk_english.py` (`:105-119`, `:48-103`)
- `scripts/rag/ingestion/chunk_utils.py` (`:39-53` docstring)
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` (size and overlap rules, `:41`)
- `tests/rag/ingestion/test_chunk_splitter.py` (`TestEnglishMarkdownCharacterization` `:1500`,
  `TestProcessFileEndToEnd` `:1037`)

## Required Changes
- Make the `accumulate_items` docstring claim match the code: name the paths it owns, and state that the
  English sentence split is a separate rule with its own emit and finalize behavior.
- State the per-path scope of `chunk_overlap` in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`
  (paragraph path, Japanese merge path, code path, sentence path), without re-listing method signatures.
- Under option 2 only: replace `_split_sentences_en`'s loop with an `accumulate_items` call and prove
  byte-identical output.

## Constraints
- Chunk content is hashed into the generation id (`scripts/rag/ingestion/pipeline_utils.py:115-127`);
  any change to sentence-derived chunk boundaries replaces active generations and re-ingests affected
  documents.
- `tests/rag/ingestion/test_chunk_splitter.py` locks current English output in
  `TestEnglishMarkdownCharacterization` (`:1500`) and `TestProcessFileEndToEnd` (`:1037`); an option-2
  change must pass them unchanged.
- The oversized-sentence rule ("kept as-is") is documented behavior
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`); changing it is out of scope here.

## Acceptance Criteria
- The `accumulate_items` docstring no longer claims something the code contradicts.
- The documentation states which chunking paths apply `chunk_overlap` and which do not.
- If option 2 is chosen: `tests/rag/ingestion/test_chunk_splitter.py` passes with no expectation edits,
  and `chunk_english.py` contains no accumulation loop of its own.
- `uv run pytest tests/rag/ingestion -q` and `uv run mypy scripts` stay green.

## Testing Expectations
- Option 1: a documentation-consistency check - add or extend a test that builds an English source with
  one paragraph longer than `max_chunk`, asserts the sentence-derived chunks contain no overlap prefix,
  and asserts the paragraph-derived chunks do. That test currently does not exist and pins the divergence
  in code instead of prose.
- Option 2: run `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py`
  unchanged, plus a byte-level comparison of chunk payloads written from a fixed fixture before and
  after.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: state the scope of `chunk_overlap` per
  chunking path and the sentence path's "oversized kept whole" rule as behavior, not as a code listing.
- Module docstrings in `scripts/rag/ingestion/chunk_english.py` and `chunk_utils.py` must describe
  ownership accurately. `tools/check_docstrings_baseline.txt:205-207` already grandfathers these files;
  if the change removes a grandfathered violation, update the baseline in the same commit
  (`--update-baseline`).

## Out of Scope
- Changing chunk boundaries, overlap length, or the oversized-sentence rule itself.
- The unused positional parameters of `accumulate_items`:
  `issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md`.
- The Japanese sentence rules and their oversized-merge behavior
  (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, Japanese section).

## Dependencies
- Depends on the owner selecting option 1 or option 2 (blocking).
- Related: `issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md` (same helper and call
  sites) and `issues/20261215-004509_chunkrev009_discard-counter-ownership.md` (discard accounting that
  the sentence path does not participate in).

## Unresolved Questions
- 不明: is the absence of `chunk_overlap` on sentence-derived chunks intentional, or an oversight from
  before `accumulate_items` existed? No rationale record was found for it.
- 不明: whether the maintainers want one accumulation loop across all four paths (option 2) or accept a
  deliberate second rule for sentence boundaries (option 1).

## AI Implementation Instruction
Default to option 1 unless the owner records option 2. Do not change any loop body before that
decision. Keep docstring and docs edits to rules and ownership; do not restate constants, method tables,
or parameter lists in `docs/`.

## Traceability
- **Workflow phase**: `python-code-review` findings converted by `issue-creator` (chunk allocation, task 11)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261215-004504
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_utils.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, `tests/rag/ingestion/test_chunk_splitter.py`
