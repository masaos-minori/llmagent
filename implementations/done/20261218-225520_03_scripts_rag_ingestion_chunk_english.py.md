## Goal

Document `ChunkEnglishMixin._split_sentences_en` in `scripts/rag/ingestion/chunk_english.py` as a deliberate second accumulation rule with its exact deviations (REQ-002), and pin the divergence with the companion tests (REQ-004, REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_english.py` — the `_split_sentences_en` docstring only.
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — the new `TestEnglishSentenceSplitRule` (new) class (Plan row 0, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the loop at `chunk_english.py:105-118` fits with `len(buf) + len(s) + 1 <= max_chunk` (`:111`), never calls `start_next_buf` (the only use in the module is the paragraph merge at `:79`), keeps a sentence longer than `max_chunk` whole (it becomes the new buffer), and appends the trailing buffer unconditionally; the current docstring at `:106` already says "Oversized sentences are kept as-is" but names neither the missing overlap nor the later min_chunk post-filter.
- The Plan's Step 2 correction holds: `_chunk_english` post-filters every merged chunk, sentence-derived ones included, on the stopword-stripped length and counts drops in the discard counters — so the min_chunk rule does apply to sentence pieces, only after the loop; the docstring must state this rather than claim an exemption (REQ-002).
- `tools/check_docstrings.py` checks module docstrings only (baseline entries are module-level), so this function-docstring edit leaves its baseline untouched (`check_evidence_freshness.py` flagged `tools/check_docstrings_baseline.txt` as changed since the Plan's evidence revision; re-verified).
- No test calls `_split_sentences_en` today (verified by search); `_make_splitter()` (`test_chunk_splitter.py:84`) is min_chunk 40, max_chunk 500, chunk_overlap 50, `en_stopwords` empty — stripped and original lengths agree, as the Plan's Tests section requires.
- Landing order: the chunkrev003 procedure (`implementations/20261218-225002_02_...`) already edits `_merge_paragraphs_en` in this file; this Plan's docstring edit sits after it (Plan Scope "after the chunkrev003 Plan"). Cross-plan overlap: chunkrev009 (discard counters) and chunkrev013 (module split) target this file later; sequencing dependency, not a conflict.

## Design decisions

- Document-and-pin (Option 1, taken): the sentence loop stays as a second rule; its two real deviations (no overlap between pieces; oversized sentences kept whole) are named in the docstring and locked by tests, so a later change to either is a deliberate decision (UNK-01, UNK-02 stay open).

## Alternatives considered

N/A: Option 2 (callbacks re-expressing the sentence split) is recorded and rejected in the Plan.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_english.py`

### Procedure
1. Extend the `_split_sentences_en` docstring (`:106`): name the two deviations from `accumulate_items` — no `chunk_overlap` prefix on the next piece (no `start_next_buf` call) and a sentence longer than `max_chunk` is kept whole, so a sentence-derived chunk can exceed `max_chunk` — and state that the `min_chunk` rule applies afterwards in `_chunk_english` on the stopword-stripped length (REQ-002).
2. Keep the existing first sentences of the docstring; the wording must agree with the `accumulate_items` docstring (seq 02) and the docs page (seq 04).

### Method
Docstring edit only; no executable statement changes (REQ-005).

### Details
The oversized-sentence rule is a second `max_chunk` exemption alongside the heading exemption documented by the chunkrev001 procedures; the texts must not contradict each other.

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: Add `TestEnglishSentenceSplitRule` (new) using `_make_splitter()` (Plan Tests): a document with a short paragraph, one oversized multi-sentence paragraph and a short paragraph through `_build_chunk_list`; sentence-derived chunks carry no overlap prefix while paragraph-derived chunks of the same document do (REQ-004, AC-3); a single sentence longer than `max_chunk` (about 700 characters) is written whole; a sentence-derived chunk shorter than `min_chunk` is dropped and the discard counters (`_discarded_count`) increment. Run it green against the unchanged code first (Plan phase 1), before the docstring edit. Keep `TestEnglishMarkdownCharacterization` and `TestProcessFileEndToEnd` unmodified (REQ-005).
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` green; two mutation checks with evidence recorded and restore: inserting a `start_next_buf` call into the sentence loop fails the no-overlap test; capping oversized sentences fails the whole-sentence test (REQ-006, AC-3).

## Compatibility considerations

`git diff` of this file shows docstring lines only (AC-1); chunk bytes unchanged, existing snapshot and end-to-end tests pass unmodified (REQ-005, AC-4).

## Security considerations

N/A: docstring text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green; both mutation results recorded (AC-3).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_docstrings.py` — green (AC-4, Plan Validation plan).

## Completion criteria

- AC-1: the docstring names both deviations and the post-loop min_chunk application; diff is docstring lines only.
- AC-3: the three pinning tests pass against unchanged code; both mutations fail them with evidence recorded.

## Out of Scope

Option 2, overlap length and boundary behavior, the Japanese sentence rules, the discard-counter ownership change (chunkrev009), `_merge_paragraphs_en` (chunkrev003 row), the docs page (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | Docstring names both deviations (no chunk_overlap prefix / no start_next_buf call; oversized sentence kept whole, so a sentence-derived chunk can exceed max_chunk) and the post-loop min_chunk application in _chunk_english on the stripped length. Diff is docstring lines only. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-084959 | 20261219-084959 | TestEnglishSentenceSplitRule (3 tests) written first and green against the unchanged code: no-overlap pin, whole-sentence pin, post-filter drop with _discarded_count == 1. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | Mutations recorded and restored: inserting a start_next_buf call into the sentence loop failed the no-overlap test; capping oversized sentences at max_chunk failed the whole-sentence test. Full tests/rag/ingestion green; docs checkers clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by sibling procedure seq 04. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (sentence docstring states the deviations); via the companion row also `REQ-004` (divergence pinned), `REQ-005` (no behavior change), `REQ-006` (mutation evidence)
- **Source issue**: issues/20261215-004504_chunkrev004_english-loop-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185537_chunkrev004_english-loop-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225520
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`, `tests/rag/ingestion/test_chunk_splitter.py`
