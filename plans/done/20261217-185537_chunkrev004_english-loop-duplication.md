## Goal
- Make the claims about the shared accumulation loop and the `chunk_overlap` rule true: the `accumulate_items` docstring names the paths it owns, the English sentence split is documented as a deliberate second rule with its exact deviations, the documentation states which paths apply `chunk_overlap`, and tests pin the divergence in code.

## Priority
Medium

## Scope
- **In-Scope** (Option 1 of the Issue, recommendation taken in UNK-01, the Issue's own default):
  - `scripts/rag/ingestion/chunk_utils.py`: the `accumulate_items` docstring only.
  - `scripts/rag/ingestion/chunk_english.py`: the `_split_sentences_en` docstring only.
  - `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: overlap scope per path, the sentence rule, and the min_chunk sentence that currently mixes paths.
  - `tests/rag/ingestion/test_chunk_splitter.py`: a test class that pins the divergence.
- **Out-of-Scope**: Option 2 (re-expressing the sentence split as callbacks of `accumulate_items`; it risks abstraction for its own sake and any boundary change replaces active generations); chunk boundaries, overlap length and the oversized-sentence rule; the unused parameters (chunkrev003); the Japanese sentence rules; discard-counter ownership (chunkrev009).
- **Dependencies**: after the chunkrev003 Plan, which edits the same `accumulate_items` docstring and call sites.
  - **Depends on**: plans/20261217-185450_chunkrev003_accumulate-unused-parameters.md | phase 2 | that phase rewrites the `accumulate_items` signature and docstring wording this Plan refines

## Background
`ChunkEnglishMixin._merge_paragraphs_en` delegates its loop to `accumulate_items`; its oversized-paragraph strategy `_split_sentences_en` carries a separate greedy loop. The `accumulate_items` docstring claims that "no path re-implements the loop".

Verified at the evidence revision (HEAD `eefad5978`):
- `_split_sentences_en` is reachable in normal runs (oversized paragraphs). Its rules: fit test `len(buf) + len(s) + 1 <= max_chunk`; no call to `start_next_buf` (no overlap into the next piece); a sentence longer than `max_chunk` is kept whole; the trailing buffer is appended unconditionally.
- The Issue's second claim is partly wrong: `_chunk_english` post-filters every merged chunk, sentence-derived ones included, with `len(stripped) >= min_chunk` on the stopword-stripped string and counts the dropped chunks in `_discarded_count` and `_discarded_chars`. So the min_chunk rule does apply to sentence pieces, only after the loop and on the stripped length, and the sentence path does participate in discard accounting. The deviations that hold are no overlap and oversized sentences kept whole (a piece longer than `max_chunk` can be written).
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states `chunk_overlap` as a blanket in the paragraph that also says text exceeding `max_chunk` is split and shorter chunks are dropped by the English path; neither statement mentions the sentence path exceptions.
- No test asserts the overlap divergence or the oversized-sentence behavior; nothing calls `_split_sentences_en` directly in `tests/`.
- `tools/check_docstrings.py` checks module docstrings only; the edits here are function docstrings, so the baseline for `chunk_english.py` and `chunk_utils.py` is unaffected.

Step 2 corrections to the Issue's wording: the "no `min_chunk` rule" deviation is not a deviation (the post-filter applies) and the "`discarded 0` while content was dropped" scenario of the Reason for Change does not occur for English sentence pieces; this is passed to the chunkrev009 Plan as input. The oversized-sentence rule means `max_chunk` is not a ceiling on the English path either, a second exemption alongside the heading exemption of the chunkrev001 Plan; the documentation edit states it.

## Problem
- The `accumulate_items` docstring promises a single loop; a fourth loop exists with different rules.
- The documentation promises overlap and a `max_chunk` split on paths that do not provide them.
- The divergence is neither tested nor named in the sentence splitter's own docstring.

## Reason for Change
- A false guarantee in a docstring is worse than none; the next contributor reads `accumulate_items` as the only accumulation site.
- An operator configuring `chunk_overlap` or `max_chunk` believes the blanket statements.

## Implementation Intent
Describe and pin the behavior without touching any loop body: tests first (they pass against the current code), then the two docstrings, then the documentation paragraph. The consolidation (Option 2) stays an owner alternative (UNK-01); a rationale for the missing sentence overlap was not found (UNK-02).

## Requirements
- `REQ-001`: The `accumulate_items` docstring names the paths it owns (code merge, English paragraph merge, Japanese sentence-pair merge) and states that the English sentence split is a separate rule; no sentence claims that no other loop exists.
- `REQ-002`: The `_split_sentences_en` docstring names its two deviations (no overlap between pieces; a sentence longer than `max_chunk` is kept whole) and states that the `min_chunk` rule is applied afterwards by `_chunk_english` on the stripped length.
- `REQ-003`: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states the per-path scope of `chunk_overlap` (code, English paragraph merge and Japanese merge apply it; the English sentence split does not), that an English sentence longer than `max_chunk` is kept whole, and that the `min_chunk` discard of the English path covers sentence-derived chunks; intent-level wording, no method table.
- `REQ-004`: Tests pin the divergence: an English source with one paragraph longer than `max_chunk` yields sentence-derived chunks with no overlap prefix while paragraph-derived chunks of the same document carry the overlap prefix; a single sentence longer than `max_chunk` is written whole; a sentence-derived chunk shorter than `min_chunk` is dropped and counted in the discard counters.
- `REQ-005`: No loop body, callback or boundary changes; chunk output is unchanged (the existing English snapshot and end-to-end tests pass unmodified).
- `REQ-006`: Mutation check recorded as evidence: adding `start_next_buf` to the sentence loop fails the no-overlap test; capping oversized sentences fails the whole-sentence test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Add the English divergence test class | REQ-004, REQ-005, REQ-006; AC-3 | Verified: nothing asserts sentence overlap, the oversized-sentence rule or sentence-piece discards; `_split_sentences_en` is not called by any test (checked in Step 3) | itself | Verified |
| `scripts/rag/ingestion/chunk_utils.py` | Modify | `accumulate_items` docstring | REQ-001, REQ-005; AC-1 | Verified: docstring says no path re-implements the loop; the function is used by three paths (checked in Step 3) | `tests/rag/ingestion/test_chunk_utils.py` | Verified |
| `scripts/rag/ingestion/chunk_english.py` | Modify | `_split_sentences_en` docstring | REQ-002, REQ-005; AC-1 | Verified: own loop; no `start_next_buf`; oversized sentence kept; post-filter in `_chunk_english` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Overlap scope and sentence rule | REQ-003; AC-2 | Verified: the size and overlap paragraph states `chunk_overlap` as a blanket (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_docstrings.py` | Checks module docstrings only; confirms function docstring edits leave the baseline unchanged | REQ-001, REQ-002 |
| `scripts/rag/ingestion/chunk_japanese.py` | The Japanese merge applies the overlap through `accumulate_items` | REQ-003 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): the two docstrings state what the code does; `git diff` of the two scripts shows docstring lines only.
- `AC-2` (REQ-003): the documentation states the overlap scope per path and the oversized-sentence rule; `uv run python tools/run_validation_gates.py` passes.
- `AC-3` (REQ-004, REQ-006): the three pinning tests pass against the unchanged code and the two mutations fail them.
- `AC-4` (REQ-005): the English snapshot and end-to-end tests pass unmodified; `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run python tools/check_docstrings.py` clean.

## Tests
- `REQ-004`: `TestEnglishSentenceSplitRule` in `tests/rag/ingestion/test_chunk_splitter.py` using `_make_splitter()` (empty stopword list, so stripped and original lengths agree): a document with a short paragraph, an oversized multi-sentence paragraph and a short paragraph; assertions on overlap prefix absence for sentence pieces and presence for paragraph pieces; a single 700-character sentence kept whole; a trailing sentence shorter than `min_chunk` dropped with `_discarded_count` incremented.
- Kept unmodified: `TestEnglishMarkdownCharacterization`, `TestProcessFileEndToEnd`.
- Mutation checks recorded as evidence: insert `start_next_buf` into the sentence loop; cap oversized sentences.
- Coverage: tests only; no executable change.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`: overlap scope per path; the sentence rule as behavior (no overlap, an oversized sentence is kept whole and can exceed `max_chunk`, the `min_chunk` discard covers sentence-derived chunks).
- The docstring edits are function-level; `tools/check_docstrings_baseline.txt` is unchanged.

## Assumptions
- Documenting the sentence rule is acceptable until the owner chooses Option 2 (UNK-01).
- Step 8b overlap judgments: the chunkrev001 Plan edits other paragraphs of the same page (heading exemption) and states a separate exemption; the chunkrev003 Plan is sequenced by the structured dependency; the chunkrev009 Plan (discard counters) takes this Plan's correction as input and edits other code: compatible; later chunk Plans edit `test_chunk_splitter.py` at other tests: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`; docstring edits have no runtime effect.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | One accumulation loop across all paths (Option 2) or a documented second rule (Option 1)? | Owner decision; Option 2 may change boundaries | Recommendation recorded and taken: Option 1 | False |
| UNK-02 | Is the missing overlap on sentence pieces intentional? | No rationale record found | Left open; the tests and docs make the current behavior explicit so a later decision is deliberate | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: new test class | 13 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_utils.py` | Modify | Low: docstring | 2 | High (88% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_english.py` | Modify | Low: docstring | 4 | High (90% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low: prose | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran and are trivial: docstring and prose edits plus a new test class; no import edge, consumer, data or operational change.
- Predictable fallout checks: `check_docstrings` unaffected (module docstrings only); docs gates read the page.
- Release units: none.

## Implementation steps
1. **Phase 1: Pinning tests**
   - [ ] Add `TestEnglishSentenceSplitRule` to `tests/rag/ingestion/test_chunk_splitter.py`; run it green against the current code; run the two mutation checks (REQ-004, REQ-005, REQ-006).
2. **Phase 2: Docstrings**
   - [ ] Edit the `accumulate_items` docstring in `scripts/rag/ingestion/chunk_utils.py` and the `_split_sentences_en` docstring in `scripts/rag/ingestion/chunk_english.py` (REQ-001, REQ-002).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; run the docs gates (REQ-003).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_docstrings.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| English chunking | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green; mutations fail |
| Docstring gate | Static | `uv run python tools/check_docstrings.py` | No new violation, no stale entry |
| Whole change | Type, lint, docs | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: documenting hides a defect the owner wants fixed → **Mitigation**: UNK-01 and UNK-02 record the decision and the open rationale; the tests make a later change deliberate.
- **Risk**: the test fixture is brittle against sentence-splitting regexes → **Mitigation**: fixtures use plain ASCII sentences ending in a period.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pinning tests | Completed | 20261219-084959 | 20261219-084959 | TestEnglishSentenceSplitRule green against the unchanged code; both mutation checks recorded. |
| 2 | Docstrings | Completed | 20261219-084959 | 20261219-084959 | accumulate_items and _split_sentences_en docstrings applied (docstring-only diffs), wording agrees with the docs page. |
| 3 | Documentation | Completed | 20261219-084959 | 20261219-084959 | 3.1.2 qualified per path; docs checkers clean. |
| 4 | Verification and deployment hand-off | Completed | 20261219-084959 | 20261219-102905 | Verification gates green (batch run); Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-225520_02_scripts_rag_ingestion_chunk_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-225520_03_scripts_rag_ingestion_chunk_english.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-225520_04_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004504_chunkrev004_english-loop-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185537
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`, `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_english.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Testing Expectations Option 1 (pin the divergence in code) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-005 | Constraints (chunk content hashed into the generation id) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-006 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (docstring claim matches the code) | `scripts/rag/ingestion/chunk_utils.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_utils.py` | Explicit in issue |
| REQ-005 | Constraints (chunk content hashed into the generation id) | `scripts/rag/ingestion/chunk_utils.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_utils.py` | Explicit in issue |
| REQ-002 | Implementation Intent Option 1 (name the sentence rule's deviations); the min_chunk deviation corrected by verification | `scripts/rag/ingestion/chunk_english.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (chunk content hashed into the generation id) | `scripts/rag/ingestion/chunk_english.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (state the per-path scope of chunk_overlap) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-2 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-225520 -->
