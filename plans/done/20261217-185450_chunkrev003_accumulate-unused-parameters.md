## Goal
- Remove the parameters that `accumulate_items` and `_split_overlong` accept and never read, update every call site, and give the separator length one expression per callback set, with byte-identical chunk output.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/rag/ingestion/chunk_utils.py` (`accumulate_items` loses `sep`, `min_chunk`, `max_chunk`, `chunk_overlap`; `_split_overlong` loses `sep`; the docstring; the `merge_text_items` call and the `_split_overlong` call inside it); `scripts/rag/ingestion/chunk_english.py` and `scripts/rag/ingestion/chunk_japanese.py` (call sites and the separator-length literal); `tests/rag/ingestion/test_chunk_utils.py` (six `accumulate_items` calls and two `_split_overlong` calls rewritten without expectation edits).
- **Out-of-Scope**: any accumulation rule or callback body, order or name; `merge_text_items`'s signature (it uses all four values); passing the limits into the callbacks instead (the alternative the Issue marks as a design decision, UNK-01); enabling ruff `ARG` rules; the English sentence loop (chunkrev004); module placement (chunkrev013); `chunk_splitter.py` (its `merge_text_items` call is unchanged).
- **Dependencies**: none; the chunkrev004 and chunkrev013 Plans start from this signature (their Plans depend on this one).

## Background
`accumulate_items` takes `sep`, `min_chunk`, `max_chunk` and `chunk_overlap` positionally, but its loop body only calls the eight callbacks, which read the limits from the caller's settings or closure. `_split_overlong(item, sep, max_chunk)` never reads `sep`.

Verified at the evidence revision (HEAD `eefad5978`):
- The loop body and `_split_overlong` body read none of the five parameters; `uv run ruff check --select ARG` on the three chunk modules reports 13 `ARG001` findings (nine in `chunk_utils.py`, four in `chunk_english.py`); four of the `chunk_utils.py` findings are the unused `accumulate_items` parameters and one is `_split_overlong`'s `sep`; the remaining findings are callback parameters that the callback protocol requires and stay.
- `accumulate_items` is called three times in `scripts/` (`chunk_utils.py` inside `merge_text_items`, `chunk_english.py`, `chunk_japanese.py`) and six times in `tests/rag/ingestion/test_chunk_utils.py`.
- `_split_overlong` has four call sites: inside `merge_text_items`, `chunk_japanese.py` (with `" "`), and two tests (`test_chunk_utils.py`).
- The English and Japanese `fits` callbacks use the literal `+ 1` for the separator length (separators `"\n"` and `" "`), while `merge_text_items` uses `len(sep)`.
- `pyproject.toml` ruff select is `E, W, F, I, UP, BLE001`, so `ARG` is not enforced.

Step 2 corrections to the Issue's wording: `_split_overlong` has two more call sites than the Issue lists (`chunk_japanese.py` and the tests), all of which change; the Japanese `fits` callback also has the `+ 1` literal (the Issue names only the English one); `chunk_splitter.py` needs no edit because it calls `merge_text_items`, whose signature is unchanged; the Issue's `ARG001` count of 13 holds.

## Problem
- A parameter that is accepted and ignored is a contract lie: the signature suggests the loop enforces limits that only the callbacks enforce.
- One quantity (separator length) has three expressions across the callback sets.

## Reason for Change
- The loop's real inputs become visible in one signature, which makes the next changes to the accumulation rules (chunkrev004) smaller.
- Static tooling cannot see this today because `ARG` is not selected.

## Implementation Intent
Behavior-preserving signature cleanup in two small steps: remove the parameters and rewrite the calls, then replace the `+ 1` literals by the length of a local separator constant that the same callback set already uses for joining. No callback body, order or name changes beyond that. A test pins the chunk output of the three paths before the edit so byte identity is checked by assertion (UNK-02).

## Requirements
- `REQ-001`: `accumulate_items` has no parameter besides `items`, the keyword-only callbacks and `initial_buffer`; `_split_overlong` takes `(item, max_chunk)`; both docstrings carry no wording implying the loop enforces the removed numbers and `accumulate_items` keeps naming its callback axes.
- `REQ-002`: All production call sites (`merge_text_items`, `_merge_paragraphs_en`, `_merge_ja_sentence_pairs` and the `_split_overlong` call in the Japanese segment callback) and all test call sites are rewritten; no test expectation changes.
- `REQ-003`: In the English and Japanese callback sets the separator is one local constant used by `fits`, `append_item` and `emit_and_overlap`, and `fits` uses its length instead of the literal `+ 1`.
- `REQ-004`: Chunk output is byte-identical: a characterization test (three paths, each with a corpus that exercises fit, overflow with overlap, oversized item and short tail) records the exact output before the edit and passes after it.
- `REQ-005`: `merge_text_items` and every public signature outside the two functions are unchanged; `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py` reports no finding for `accumulate_items` and `_split_overlong` parameters.
- `REQ-006`: Mutation check recorded as evidence: changing the separator constant in one path fails the characterization test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify | Drop the unused parameters; rewrite the two inner calls; docstring | REQ-001, REQ-002, REQ-005; AC-1, AC-2 | Verified: loop body and `_split_overlong` body read none of the five parameters; `merge_text_items` calls both (checked in Step 3) | `tests/rag/ingestion/test_chunk_utils.py` | Verified |
| `scripts/rag/ingestion/chunk_english.py` | Modify | Call site; separator constant and length | REQ-002, REQ-003; AC-1, AC-3 | Verified: `accumulate_items(non_empty, "\n", ...)`, `+ 1` in `fits` and `"\n"` in `append_item` and `emit_and_overlap` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Call sites; separator constant and length | REQ-002, REQ-003; AC-1, AC-3 | Verified: `accumulate_items(pairs, " ", ...)`, `_split_overlong(item[0], " ", ...)`, `+ 1` in `fits` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_utils.py` | Modify | Rewrite six `accumulate_items` and two `_split_overlong` calls; add the characterization test | REQ-002, REQ-004, REQ-006; AC-2, AC-4 | Verified: six `accumulate_items` calls and two `_split_overlong` calls (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Calls `merge_text_items` positionally; unchanged because that signature is unchanged | REQ-005 |
| `scripts/rag/ingestion/pipeline_utils.py` | `compute_chunk_generation_id` hashes chunk content, which is why bytes must not change | REQ-004 |
| `tests/rag/ingestion/test_chunk_splitter.py` | Markdown characterization, overlap and tokenizer-independence tests; unmodified regression net | REQ-004 |
| `pyproject.toml` | Ruff select set (no `ARG`) and the coverage `omit` list | REQ-005 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -n "accumulate_items\(|_split_overlong\(" scripts tests` shows the new argument lists only; the two functions read every parameter they declare.
- `AC-2` (REQ-005): `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py` reports no `ARG001` for `accumulate_items` or `_split_overlong` parameters.
- `AC-3` (REQ-003): no `+ 1` separator literal remains in the English and Japanese `fits` callbacks.
- `AC-4` (REQ-004, REQ-006): the characterization test passes before and after; the whole chunk suite passes with only call rewritings; the mutation fails the test.
- `AC-5` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-004`: `TestAccumulateOutputCharacterization` in `tests/rag/ingestion/test_chunk_utils.py`: `merge_text_items` (code, separator `"\n\n"`), `_merge_paragraphs_en` and `_merge_ja_sentence_pairs` through a real `ChunkSplitter`; each corpus exercises a fitting run, an overflow with overlap, an oversized item and a short tail; exact expected lists are recorded from the current code first (Phase 1).
- Rewritten without expectation changes: `TestAccumulateItemsBranches`, the pair-callback tests, `_split_overlong` tests.
- Kept unmodified: `TestEnglishMarkdownCharacterization`, `TestJapaneseMarkdownChunking`, `TestJapaneseMergeRegression`, `TestTokenizerIndependence`, `TestJapaneseChunkOverlap`.
- Mutation check recorded as evidence: change a separator constant; the characterization test fails.
- Coverage: the changed lines are covered by these tests.

## Documentation Impact
- No user-facing documentation change. The `accumulate_items` docstring drops wording implying the loop enforces the removed numbers (REQ-001). `docs/21_rag/` does not name the function signature (checked by search during implementation).

## Assumptions
- The callbacks keep capturing the limits from the caller (UNK-01 recommendation taken).
- The `+ 1` literals equal the separator length for `"\n"` and `" "`, so replacing them changes no behavior (UNK-03).
- Step 8b overlap judgments: the chunkrev001 and chunkrev002 Plans edit comments and the payload builder in `chunk_splitter.py` (not touched here); the chunkrev004 Plan (English loop) and chunkrev013 Plan (module split) start from this Plan's signatures through their own structured dependencies; `test_chunk_utils.py` is also a target of later chunk Plans at other tests: compatible.
- `scripts/` and `tests/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Should the shared loop own the size limits (callbacks receive them) instead of callbacks capturing them? | Design decision touching all 24 callbacks | Recommendation recorded and taken: no; delete the unused parameters only | False |
| UNK-02 | Is there an existing byte-level pin for all three paths? | Markdown snapshot tests cover English and Japanese heading paths only | Resolved by the Plan: add the characterization test first | False |
| UNK-03 | Is the `+ 1` an intentional separator length or a leftover? | Behavior identical today | Recommendation recorded and taken: derive it from the separator constant | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify | Medium: shared helper signatures | 2 | High (88% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_english.py` | Modify | Low: call site and separator | 4 | High (90% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Low: call sites and separator | 4 | High (95% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_utils.py` | Modify | Low: call rewrites and one test class | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran: `accumulate_items` and `_split_overlong` importers are the two mixin modules, `chunk_utils.py` and tests (no external caller); no new import edge; no data change; no operational dependency.
- Predictable fallout checks: `ruff --select ARG` on the touched functions; `radon` unchanged; module sizes fall slightly; `vulture` none.
- Release units: none.

## Implementation steps
1. **Phase 1: Characterization**
   - [ ] Add `TestAccumulateOutputCharacterization` to `tests/rag/ingestion/test_chunk_utils.py` with outputs recorded from the current code; run green (REQ-004).
2. **Phase 2: Remove the unused parameters**
   - [ ] Edit `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_english.py` and `scripts/rag/ingestion/chunk_japanese.py`; rewrite the calls in `tests/rag/ingestion/test_chunk_utils.py`; run `uv run pytest tests/rag/ingestion -q` (REQ-001, REQ-002, REQ-005).
3. **Phase 3: Separator length**
   - [ ] Introduce the separator constant and replace the `+ 1` literals in the English and Japanese callback sets; run the suite and the mutation check (REQ-003, REQ-006).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Chunk helpers | Unit | `uv run pytest tests/rag/ingestion/test_chunk_utils.py -q` | Green |
| Chunk paths | Regression | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green, unmodified |
| Unused parameters | Static | `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py` | No finding for the two functions' parameters |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a changed separator length alters output → **Mitigation**: the Phase 1 characterization test and the existing snapshot tests; the constant equals the previous literal.
- **Risk**: a hidden caller of the removed parameters → **Mitigation**: `rg` over `scripts` and `tests`; mypy fails on a stale call.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterization | Completed | 20261219-084959 | 20261219-084959 | TestAccumulateOutputCharacterization green before and after the code edit; hand-traced JA golden corrected against the actual run. |
| 2 | Remove the unused parameters | Completed | 20261219-084959 | 20261219-084959 | Parameters removed, call sites and docstrings updated; ARG finding recorded: 9 before / 4 after for this file, the plan's 13/8 numbers are stale. |
| 3 | Separator length | Completed | 20261219-084959 | 20261219-084959 | sep constants + len(sep) applied in both mixins; no +1 literal remains in the in-scope callbacks; mutation checks recorded. |
| 4 | Verification and deployment hand-off | Completed | 20261219-084959 | 20261219-102905 | Verification gates green (batch run); Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-225002_01_scripts_rag_ingestion_chunk_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-225002_02_scripts_rag_ingestion_chunk_english.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-225002_03_scripts_rag_ingestion_chunk_japanese.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185450
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_english.py`, `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_utils.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the unused parameters; docstring) | `scripts/rag/ingestion/chunk_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_utils.py` | Explicit in issue |
| REQ-002 | Required Changes (update call sites); two extra _split_overlong call sites found in verification | `scripts/rag/ingestion/chunk_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_utils.py` | Confirmed by repository evidence |
| REQ-005 | Acceptance Criteria (no ARG001 for the two functions; merge_text_items unchanged) | `scripts/rag/ingestion/chunk_utils.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_utils.py` | Explicit in issue |
| REQ-002 | Required Changes (update call sites); two extra _split_overlong call sites found in verification | `scripts/rag/ingestion/chunk_english.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (replace the + 1 literals); the Japanese literal is a verification finding | `scripts/rag/ingestion/chunk_english.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (update call sites); two extra _split_overlong call sites found in verification | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (replace the + 1 literals); the Japanese literal is a verification finding | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (update call sites); two extra _split_overlong call sites found in verification | `tests/rag/ingestion/test_chunk_utils.py` | 1, 2 | AC-2, AC-4 | `tests/rag/ingestion/test_chunk_utils.py` | Confirmed by repository evidence |
| REQ-004 | Constraints (output byte-identical) | `tests/rag/ingestion/test_chunk_utils.py` | 1, 2 | AC-2, AC-4 | `tests/rag/ingestion/test_chunk_utils.py` | Explicit in issue |
| REQ-006 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_utils.py` | 1, 2 | AC-2, AC-4 | `tests/rag/ingestion/test_chunk_utils.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-225002 -->
