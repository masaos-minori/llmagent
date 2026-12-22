# Plan: Record the Japanese final-buffer drop in the discard counters

## Goal
- Make the Japanese path's final-buffer drop in `finalize_buffer` visible to the per-file discard counters and the discard log line, correct the chunking doc's unconditional retention claim, and pin the behavior in tests.

## Priority
Medium

## Scope
- **In-Scope**: one hook call in the empty-`result` branch of `finalize_buffer`; `ja` test cases in `TestDiscardLogging` and `TestDiscardOwnership`; one sentence added to the `rag_02_03` size-rule paragraph.
- **Out-of-Scope**: the approximate item count on the code path (chunkrev009 Out-of-Scope); the code path's character total (the chunkrev002 issue and its plan own it); merge behavior itself; separator policy design.
- **Dependencies**: plans 20261217-190018 chunkrev009 discard-counter-ownership (closed, landed) — the ownership contract and the open `UNK-02` this Plan answers; 20261119-164553 ragcrv004 silent-chunk-discard-logging (closed, landed) — the audit feature whose coverage gap this closes. No `Depends on` bullets needed for closed plans; the overlap with the open plan 20261222-175438 on `tests/rag/ingestion/test_chunk_splitter.py` is judged compatible (Assumptions).

## Background
- `scripts/rag/ingestion/chunk_japanese.py` `finalize_buffer` (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`)): keeps the buffer when its length is at least `min_chunk` (`scripts/rag/ingestion/chunk_japanese.py:199` (`min_chunk`)), merges into the last chunk when `result` is non-empty (`scripts/rag/ingestion/chunk_japanese.py:201` (`result`)), and otherwise returns with neither emission nor a discard record — there is no else branch. Mid-loop short items are retained by `short_tail` (`scripts/rag/ingestion/chunk_japanese.py:181` (`short_tail`)), so the final flush is the only unrecorded drop.
- `rg "_record_discard" scripts/rag/ingestion/chunk_japanese.py` finds no call site (confirmed in Step 2); `ChunkEnglishMixin` records its drops (`scripts/rag/ingestion/chunk_english.py:41` (`_record_discard`)) and `ChunkSplitter` records the heading and code drops (`scripts/rag/ingestion/chunk_splitter.py:436` (`_record_discard`), `scripts/rag/ingestion/chunk_splitter.py:463` (`_record_discard`)) through the hook it owns (`scripts/rag/ingestion/chunk_splitter.py:225` (`_record_discard`)). `process_file` logs the discard summary only when `self._discarded_count > 0` (`scripts/rag/ingestion/chunk_splitter.py:338` (`_discarded_count`)).
- Step 2 reproduction agrees with the Issue: `_chunk_japanese` on one short sentence returns `[]` with `discarded_count == 0` and `discarded_chars == 0` (throwaway, `min_chunk=50`, `max_chunk=100`).
- `TestDiscardLogging` (`tests/rag/ingestion/test_chunk_splitter.py:1869` (`TestDiscardLogging`)) has four tests, all `lang="en"` inputs, filtered on `discard_reason == "below_min_chunk"` (`tests/rag/ingestion/test_chunk_splitter.py:1912` (`below_min_chunk`)); no `ja` case exists. `TestDiscardOwnership` (`tests/rag/ingestion/test_chunk_splitter.py:1824` (`TestDiscardOwnership`)) pins the counters and hook ownership; `TestJapaneseMergeRetention` (`tests/rag/ingestion/test_chunk_splitter.py:513` (`TestJapaneseMergeRetention`)) pins the merge-into-last-chunk rule and stays untouched.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`) states short chunks are "retained by the Japanese merge" — true only when at least one chunk already exists (`short_tail` mid-loop retention plus the `elif result` merge); the empty-`result` drop is not stated.
- `UNK-02` of plan 20261217-190018 chunkrev009 (archived) is open: whether the Japanese path needs its own discard vocabulary. This Plan records the recommended option (see Assumptions); the archived plan is not edited — its closure is recorded here.

## Problem
- Silent content loss for short Japanese sources is indistinguishable from a healthy run: the audit counters under-report one of the four chunk paths and the docs assert the opposite of the empty-`result` behavior.

## Reason for Change
- `chunkrev009` established that `ChunkSplitter` owns the counters and every path records its drops; the Japanese finalize path is the remaining unrecorded site, and `UNK-02` awaits exactly this evidence.

## Implementation Intent
- Call `self._record_discard(1, len(buf[0]))` in the empty-`result` branch of `finalize_buffer` before returning, under the existing `below_min_chunk` reason recorded by the hook; add `ja` cases to the two test classes; state the drop-when-no-chunk-exists case in the `rag_02_03` size-rule paragraph. Merge behavior unchanged.

## Requirements
- `REQ-001`: the empty-`result` branch of `finalize_buffer` records the drop through the host hook (`self._record_discard(1, len(buf[0]))`); the merge-into-last-chunk rule and the keep-branch are unchanged.
- `REQ-002` (recommended option of the `UNK-02` owner decision): the recorded reason reuses the existing `below_min_chunk` vocabulary; no distinct no-chunk-produced reason is introduced. Rationale: the drop is a `min_chunk` size-rule violation on the same measurement basis, the `TestDiscardLogging` filter and the log-line format key on `below_min_chunk`, and a distinct reason would require new vocabulary, doc wording, and test filters. The accounting fix lands either way, so this is an assumption to confirm, not a blocking decision.
- `REQ-003`: `TestDiscardLogging` gains a `ja` case (whole text under `min_chunk` produces a discard log record with reason `below_min_chunk`), and `TestDiscardOwnership` pins the Japanese path's counters through the same boundary contract.
- `REQ-004`: the `rag_02_03` size-rule paragraph states the Japanese drop case: retention holds only when at least one chunk exists; a first-buffer drop is recorded as a discard.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify: hook call in the empty-`result` branch of `finalize_buffer` | The Issue's primary defect: the only unrecorded drop path | REQ-001, REQ-002; AC-1 | `scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`), `:201` (`result`) (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify: `ja` case in `TestDiscardLogging`, Japanese-path pin in `TestDiscardOwnership` | Required Changes item 2 | REQ-003; AC-2 | `tests/rag/ingestion/test_chunk_splitter.py:1869` (`TestDiscardLogging`), `:1912` (`below_min_chunk`), `:1824` (`TestDiscardOwnership`) (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify: size-rule paragraph gains the Japanese drop case | Required Changes item 3; current wording asserts the opposite for the empty-`result` case | REQ-004; AC-3 | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`) states unconditional retention (checked in Step 2) | N/A: no test for docs prose | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Counter and hook ownership (chunkrev009 landed, reference only: not modified); `process_file` log gate | REQ-001, REQ-003 |
| `plans/done/20261217-190018_chunkrev009_discard-counter-ownership.md` | Open `UNK-02` the vocabulary choice answers; the ownership contract | REQ-001, REQ-002 |
| `plans/done/20261119-164553_ragcrv004_silent-chunk-discard-logging.md` | The discard-audit feature whose `ja` coverage gap this closes | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): the reproduction case (Japanese text shorter than `min_chunk`, no chunk yet) yields `discarded_count == 1`, `discarded_chars == len(text)`, and a discard log line.
- AC-2 (REQ-003): `tests/rag/ingestion/test_chunk_splitter.py` stays green with the new `ja` cases.
- AC-3 (REQ-004): `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states the drop-when-no-chunk-exists case.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` (Issue Testing Expectations; no full-suite run).
- New tests: `ja` case in `TestDiscardLogging` (discard log record with reason `below_min_chunk`), Japanese-path pin in `TestDiscardOwnership`. Existing pins unchanged: `TestJapaneseMergeRetention` (merge rule), the four en `TestDiscardLogging` tests.

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` size-rule paragraph (task mapping: RAG pipeline spec, `docs/00_index.md`); driven by REQ-004. `UNK-02` closure is recorded in this Plan's Assumptions (archived plans are not edited).

## Assumptions
- Step 8b overlap judgment: at freeze time this Plan reported no overlap; after plan 20261222-190235 (chunkrev002) was frozen, the check reports overlap on `tests/rag/ingestion/test_chunk_splitter.py` with it. Judged compatible: this Plan adds `ja` cases to `TestDiscardLogging` and `TestDiscardOwnership`, chunkrev002 adds a dropped-items arithmetic test; different test classes. The open plan 20261222-175438_ingestrev002_free-text-failure-reasons cites `tests/rag/ingestion/test_chunk_splitter.py` only as a Related Tests file, not as a target row; its changes (the pinned prepare test, failure-reason vocabulary) do not contradict this Plan's additions, and the docs files differ (`rag_02_03` versus `rag_02_04`). No dependency order required.
- Owner decision recorded per the memo1 policy with the recommended option (`UNK-02`): reuse the existing `below_min_chunk` vocabulary rather than a distinct no-chunk-produced reason. Rationale in REQ-002. This is an assumption to confirm, not a resolved fact; the accounting fix lands either way.
- The hook call is added in the empty-`result` branch only; the keep-branch (`len >= min_chunk`) and the merge branch are untouched, so the `TestJapaneseMergeRetention` pins stay green by construction.
- `chunk_splitter.py` is not modified (reference only), so the issue's Target Files row for it becomes a Reference Files row; the target table stays at three rows, consistent with the Path A classification.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | `UNK-02` vocabulary choice (existing `below_min_chunk` versus a distinct no-chunk reason) — the owner decision | Owner intent is not in the repository | Owner confirmation; the recommended option (reuse `below_min_chunk`) proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Low (one hook call in one branch; consumers are the module plus tests, checked in Step 3) | 2 | High (95% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- Consumer scan (Path A, trigger: shared counter contract): `_record_discard` callers are the mixins through the documented hook contract (`scripts/rag/ingestion/chunk_english.py:27` (`Callable`)); adding a call from `chunk_japanese.py` uses the same hook, no signature change; no tools/, db/, or `mcp_servers/` consumer reads the counters directly.
- Predictable fallout check: `scripts/rag/ingestion/chunk_japanese.py` is 9,417 B against the 32,768 B size gate (headroom 23,351 B); the added hook call is one line, so the gate stays green — confirm at the gate run. Pinned behavior: the four en `TestDiscardLogging` tests and the `below_min_chunk` filter must stay green; the docs quality gate (`check_docs_quality.py`) covers the changed `rag_02_03` paragraph. `chunk_japanese.py` has no `inspect.getsource` pins (Step 2 grep).
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `76e90cad56be07777dfbbeec642225cd19d9668d` (one run for the batch, idempotent-command rule): filtered suite 0 failed, 20326 passed, 1 skipped; overall `scripts/` coverage 97%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines (the added branch line is covered by the new `ja` test).

## Implementation steps
1. **Phase 1: Counter record**
   - [ ] Add the hook call in the empty-`result` branch of `finalize_buffer` (`scripts/rag/ingestion/chunk_japanese.py`, row 1) (REQ-001, REQ-002; AC-1).
2. **Phase 2: Tests**
   - [ ] Add the `ja` case to `TestDiscardLogging` and the Japanese-path pin to `TestDiscardOwnership` (`tests/rag/ingestion/test_chunk_splitter.py`, row 2) (REQ-003; AC-2).
3. **Phase 3: Documentation**
   - [ ] Add the Japanese drop case to the size-rule paragraph (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, row 3) (REQ-004; AC-3).
4. **Phase 4: Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py`, `uv run python tools/run_validation_gates.py`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `tests/rag/ingestion/test_chunk_splitter.py` | Targeted pytest | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | new branch line covered by the `ja` test |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Manual review against the size-rule paragraph | `uv run python tools/run_validation_gates.py` | AC-3 |

## Risks
- **Risk**: the `TestDiscardLogging` filter keys on `discard_reason == "below_min_chunk"`; if the owner later rejects the recommended vocabulary option (UNK-01), the `ja` test written under `below_min_chunk` must be reworded → **Mitigation**: the assumption is recorded; the code fix is vocabulary-agnostic because the hook itself sets the reason, so only the test string and doc sentence would change.
- **Risk**: adding the hook call changes what the en/markdown pins observe only if `finalize_buffer` is shared with another path — it is not: `finalize_buffer` is defined inside the Japanese path (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`)) and passed to `accumulate_items` only there → **Mitigation**: the four en `TestDiscardLogging` tests stay green by construction; targeted run confirms.
- **Risk**: shared test home `tests/rag/ingestion/test_chunk_splitter.py` with the open plan 20261222-175438 → **Mitigation**: no target-row overlap reported at Step 8b; different test classes, no design contradiction, no dependency order required.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Counter record (`scripts/rag/ingestion/chunk_japanese.py`) | Completed | — | 20261222-210718 |  |
| 2 | Phase 2: Tests (`tests/rag/ingestion/test_chunk_splitter.py`) | Completed | — | 20261222-210718 |  |
| 3 | Phase 3: Documentation (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`) | Completed | — | 20261222-212118 |  |
| 4 | Phase 4: Verification | Completed | — | 20261223-002914 | merged-tree end-of-batch verification: targeted trio 166 passed; full suite 20388 passed 1 skipped (313s) + mdq boundary 13 passed; diff-cover --fail-under 90 Pass (97%, 89 changed lines since 9cb1e124f); batch landed via commit 9ea62586a, verified on origin/master e4a10658e |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-194333_01_scripts_rag_ingestion_chunk_japanese.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-194333_03_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-052000_chunkrev001_ja-discard-unrecorded-drop.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-185632
- **Evidence revision**: 76e90cad56be07777dfbbeec642225cd19d9668d
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Summary and Required Changes item 1; Step 2 confirms no `_record_discard` call site in the module | `scripts/rag/ingestion/chunk_japanese.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Unresolved Questions (`UNK-02` in the archived plan); recommended option recorded per the memo1 policy | `scripts/rag/ingestion/chunk_japanese.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Needs confirmation |
| REQ-003 | Testing Expectations; Step 2 confirms `TestDiscardLogging` has four `lang="en"` tests and no `ja` case | `tests/rag/ingestion/test_chunk_splitter.py` | 2, 4 | AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; Step 2 confirms the size-rule paragraph states unconditional retention | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 3 | AC-3 | N/A: no test for docs prose | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-194333 -->
