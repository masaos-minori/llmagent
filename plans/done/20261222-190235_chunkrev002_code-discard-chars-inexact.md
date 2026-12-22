# Plan: Fix the code path's exact-character-total claim on dropped items

## Goal
- Make `discarded_chars` on the code path count the dropped items themselves rather than a length diff that excludes inserted separators, and align the comment, docstring, and docs wording with the chosen semantics.

## Priority
Medium

## Scope
- **In-Scope**: the dropped-items accounting route (the issue's review preference, recorded as the recommended option): `merge_text_items` surfaces the dropped-buffer characters at its existing drop sites through an optional callback; `_chunk_code` records the surfaced total through the existing hook; the comment and `_approx_discarded_block_count` docstring state the semantics; one sentence in `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`; the regression test.
- **Out-of-Scope**: the approximate discarded-item count (chunkrev009 Out-of-Scope, stays approximate); separator policy design; the Japanese unrecorded drop (the chunkrev001 plan in this batch owns it); `merge_text_items` merging behavior itself (settled, ragcrv005/ragcrv006 landed).
- **Dependencies**: plans 20261119-164553 ragcrv004 silent-chunk-discard-logging (closed, landed) — the audit metric corrected here; 20261217-190018 chunkrev009 discard-counter-ownership (closed, landed) — its Out-of-Scope note accepts the approximate count, not false exactness. Open-plan overlaps are judged compatible (Assumptions).

## Background
- `scripts/rag/ingestion/chunk_splitter.py` `_chunk_code` (`scripts/rag/ingestion/chunk_splitter.py:447` (`_chunk_code`)) records `self._record_discard(approx_count, diff)` where `diff = sum(len(b) for b in blocks) - sum(len(c) for c in chunks)` (`scripts/rag/ingestion/chunk_splitter.py:461` (`diff`)), guarded by `if diff > 0:` (`scripts/rag/ingestion/chunk_splitter.py:462` (`diff`)). The comment at `scripts/rag/ingestion/chunk_splitter.py:459` (`exact`) claims the character total is exact; `_approx_discarded_block_count` (`scripts/rag/ingestion/chunk_splitter.py:468` (`_approx_discarded_block_count`)) repeats "The character total (discarded_chars) is exact" (`scripts/rag/ingestion/chunk_splitter.py:476` (`_discarded_chars`).
- Step 2 reproduction confirms the Issue: blocks 5/30/5, separator `"\n\n"`, `min_chunk=10`, `max_chunk=18` → chunks of 18 and 19, recorded `diff` = 3, true dropped characters = 5 (the 2-character separator was inserted into the second chunk, so the diff under-counts by the inserted-separator total). The `diff > 0` guard means a drop whose length is covered by inserted separators records nothing at all, and `process_file`'s gate (`scripts/rag/ingestion/chunk_splitter.py:338` (`_discarded_count`)) then emits no log line. Confirmed at `76e90cad56be07777dfbbeec642225cd19d9668d`.
- `scripts/rag/ingestion/chunk_utils.py` `merge_text_items` (`scripts/rag/ingestion/chunk_utils.py:96` (`merge_text_items`)) has two drop sites that already know the dropped buffer: `place_oversized` (`scripts/rag/ingestion/chunk_utils.py:129` (`pieces`) drops the short buffer, and `finalize_buffer` (`scripts/rag/ingestion/chunk_utils.py:141` (`finalize_buffer`)) drops it when `result` is empty (`scripts/rag/ingestion/chunk_utils.py:146` (`result)` is the merge branch; there is no else). The helper's contract docstring (`scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`)) states the size invariant qualified elsewhere in this plan for issue 5's docstring item; the accounting fix does not change merging.
- Pins that must stay green: `tests/rag/ingestion/test_chunk_splitter.py:1824` (`TestDiscardOwnership`) pins `discarded_chars == 4` (`tests/rag/ingestion/test_chunk_splitter.py:1843` (`_discarded_chars`) and `== 3` (`tests/rag/ingestion/test_chunk_splitter.py:1849` (`_discarded_chars`)) for single-block drops — under dropped-items accounting these stay equal (single item, no inserted separator). `test_T_003_short_code_block_logs_discard` (`tests/rag/ingestion/test_chunk_splitter.py:1953` (`test_T_003_short_code_block_logs_discard`)) is also a single-block drop. `tests/rag/ingestion/test_chunk_utils.py` imports `merge_text_items` at `tests/rag/ingestion/test_chunk_utils.py:13` (`merge_text_items`) and calls it positionally throughout; an optional trailing callback keeps every call site green.
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states the discard measurement basis (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`)) and the logging rule (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:53` (`below_min_chunk`)); no sentence states the code-path basis explicitly, which is the wording gap the Issue's Documentation Impact names.

## Problem
- The audit metric is biased downward on the code path — the path with the most merging — so operators comparing `discarded_chars` against inputs get systematically low numbers, and the exactness claims the code itself makes are false.

## Reason for Change
- `ragcrv004` introduced the counters specifically as an audit metric; an exactness claim that the merge arithmetic breaks is the failure mode the claim exists to prevent.

## Implementation Intent
- Accounting route: add an optional `on_discarded` callback parameter to `merge_text_items`; the existing drop sites call it with the dropped buffer's character length; `_chunk_code` passes a callback that accumulates the total and records it through `_record_discard` with the existing approximate item count when any drop occurred. Update the comment and the `_approx_discarded_block_count` docstring so they describe the dropped-items basis. Add the regression test pinning the 5/30/5 sequence. State the basis in the `rag_02_03` wording.

## Requirements
- `REQ-001`: `merge_text_items` gains an optional callback that reports each dropped buffer's character length at the existing drop sites (`place_oversized` and the empty-`result` branch of `finalize_buffer`); merging behavior is unchanged; existing positional call sites stay green.
- `REQ-002`: `_chunk_code` records `discarded_chars` from the surfaced dropped-item characters, not from the length diff; the comment at `scripts/rag/ingestion/chunk_splitter.py:459` (`exact`) and the docstring sentence at `scripts/rag/ingestion/chunk_splitter.py:476` (`discarded_chars`) state the dropped-items basis.
- `REQ-003`: the regression test asserts `discarded_chars` equals the dropped block length (5) for the blocks 5/30/5 sequence, and the existing pins stay green unmodified.
- `REQ-004`: `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` gains one sentence stating the code-path discard basis under the chosen semantics, in the discard-accounting wording area (the size-rule/logging paragraphs).
- Constraint: the approximate item count stays approximate (`_approx_discarded_block_count` unchanged in behavior); `process_file`'s `discarded_count > 0` gate is unchanged; the recording condition becomes "dropped characters > 0", so a drop covered by inserted separators now records instead of silently skipping.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify: optional `on_discarded` callback called at the two existing drop sites | Required Changes item 1 via the AI instruction: surface from the helper, not reconstruct in `_chunk_code` | REQ-001; AC-1 | `scripts/rag/ingestion/chunk_utils.py:129` (`pieces`), `scripts/rag/ingestion/chunk_utils.py:146` (`result`), `scripts/rag/ingestion/chunk_utils.py:96` (`merge_text_items`) (checked in Step 2) | `tests/rag/ingestion/test_chunk_utils.py` (green unmodified, see Background) | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify: `_chunk_code` records the surfaced dropped total; comment and docstring state the basis | The Issue's primary defect: the false exactness claim | REQ-002, REQ-003; AC-1, AC-2 | `scripts/rag/ingestion/chunk_splitter.py:461` (`diff`), `:459` (`exact`), `:476` (`discarded_chars`) (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify: regression test pinning the 5/30/5 sequence | Required Changes item 2 | REQ-003; AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py:1843` (`_discarded_chars`) and `test_T_003` `:1953` stay green; new test added in `TestDiscardOwnership` or `TestDiscardLogging` per existing class structure (checked in Step 2) | itself | Verified |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify: one sentence stating the code-path dropped-items basis | Issue Documentation Impact | REQ-004; AC-3 | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`), `:53` (`below_min_chunk`) are the wording area, silent on the code-path basis (checked in Step 2) | N/A: no test for docs prose | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_chunk_utils.py` | Pins `merge_text_items` behavior positionally; must stay green unmodified under the optional-callback design | REQ-001; AC-2 |
| `scripts/rag/ingestion/chunk_splitter.py` `process_file` gate (`scripts/rag/ingestion/chunk_splitter.py:338` (`_discarded_count`)) | Log gating unchanged; behavior change limited to what gets recorded | Constraint; AC-1 |
| `plans/done/20261119-164553_ragcrv004_silent-chunk-discard-logging.md` | The audit feature whose exactness claim is corrected | Problem |
| `plans/done/20261217-190018_chunkrev009_discard-counter-ownership.md` | Accepted approximate item count; ownership contract for the hook | Constraint; REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): the reproduction case records 5 dropped characters (or the chosen restatement semantics are implemented consistently); the guard no longer suppresses a real drop.
- AC-2 (REQ-003): `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py` green — existing pins unmodified, new regression test passing.
- AC-3 (REQ-004): `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states the dropped-items basis.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` (Issue Testing Expectations) plus `tests/rag/ingestion/test_chunk_utils.py` to confirm pins stay green unmodified. No full-suite run.
- New test: dropped-items arithmetic for the blocks 5/30/5 sequence (`discarded_chars == 5`).

## Documentation Impact
- `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` discard-accounting wording (task mapping: RAG pipeline spec, `docs/00_index.md`); driven by REQ-004. Comment and docstring wording changes are in target row 2.

## Assumptions
- Step 8b overlap judgment: the post-freeze check reports three target overlaps — `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` and `tests/rag/ingestion/test_chunk_splitter.py` with the open plan 20261222-185632 (chunkrev001), and `scripts/rag/ingestion/chunk_splitter.py` with the open plan 20261222-175438 (ingestrev002). All three are judged compatible: chunkrev001 adds `ja` test cases and one size-rule sentence, this Plan adds an arithmetic test and one accounting-basis sentence — different test classes and different docs sections; the ingestrev002 changes are around failure classification, not `_chunk_code`. No contradiction, no dependency order required; the batch processes in queue order.
- Owner decision recorded per the memo1 policy with the recommended option: the dropped-items accounting route (the Issue's review preference) rather than the net-of-separators restatement. Rationale: the audit metric exists to be truthful, the helper already knows the dropped items, and the AI instruction prefers surfacing them; the restatement would keep a biased number under a qualified label. This is an assumption to confirm, not a resolved fact.
- Design decision: the callback is an optional trailing parameter, not a return-shape change, so all `test_chunk_utils.py` pins stay green unmodified; alternative (return a tuple) rejected on pin-breakage grounds.
- The recording condition changes from `diff > 0` to "dropped characters > 0": single-block drops (the existing pins) are unaffected because for a single dropped item the dropped length equals the old diff; only separator-covered drops gain visibility — an intended behavior addition, flagged here.
- `scripts/rag/ingestion/chunk_splitter.py` headroom to the size gate is 1,520 B (31,248 B); the change replaces the diff computation with the callback recording and adjusts two comment lines, roughly 3 net lines — confirm at the gate run.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Accounting route vs net-of-separators restatement — the owner decision | Owner intent is not in the repository | Owner confirmation; the recommended option (dropped-items accounting) proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Modify | Medium (shared helper contract gains an optional callback; consumers are `chunk_splitter._chunk_code` and `test_chunk_utils.py` pins, checked in Step 3) | 1 | High (89% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Medium (recording semantics change on the code path; consumers are the module itself plus test pins, checked in Step 3; 1,520 B headroom to the size gate) | 5 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- Path classification (Step 3): Path B, four target files (exceeds the Path A limit of 3). The helper signature gains an optional parameter, which is a contract change to a shared helper, so Path B applies on the interface criterion as well.
- Consumer scan (Path B): `merge_text_items` production callers are `scripts/rag/ingestion/chunk_splitter.py:450` (`merge_text_items`) only; test consumers call it positionally (no keyword use found in `tests/rag/ingestion/test_chunk_utils.py`); the English and Japanese merges use `accumulate_items` directly, not `merge_text_items`, so they are unaffected. `_chunk_code` consumers are `ChunkSplitter.process_file`/`_build_chunk_list` and the two test pins. No tools/, db/, or `mcp_servers/` consumer reads `discarded_chars`.
- Architecture analysis (Path B): no new imports; `chunk_splitter.py` already imports `merge_text_items` from `chunk_utils.py` (`scripts/rag/ingestion/chunk_splitter.py:450` (`merge_text_items)`); `chunk_utils.py` stays dependency-free. `uv run lint-imports` at this cycle: 10 kept, 0 broken. The optional callback uses `collections.abc.Callable`, already imported in `chunk_utils.py` (`scripts/rag/ingestion/chunk_utils.py:11` (`Callable`)) — confirm at implementation.
- Historical analysis (Path B): `Churn (30d)` and `Bus Factor` in Affected areas are the values `tools/fill_affected_areas.py` reported for this cycle (1, 5, 6, 4).
- Operational dependency inspection (Path B): N/A — no MCP server, DB, or dependency change, so no `ss`/`fuser`/`pip-audit` targets; recorded as not applicable.
- Persisted schema check: N/A for SQLite (no DDL, schema version, or migration). Journal and sidecar shapes are unchanged; the counters are in-memory per-file values, not persisted.
- Predictable fallout check: pins listed in Background stay green by construction (single-block drops record identically); the docs quality gate covers the changed `rag_02_03` sentence; no `inspect.getsource` pins in `tests/rag/ingestion/` (Step 2 grep); no exact-format pins on the log line beyond `test_T_004`. The behavior addition (separator-covered drops now recorded) is flagged in Assumptions as intentional.
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `76e90cad56be07777dfbbeec642225cd19d9668d` (one run for the batch, idempotent-command rule): filtered suite 0 failed, 20326 passed, 1 skipped; overall `scripts/` coverage 97%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines; the new branch (dropped-character recording) is covered by the regression test, and the callback-call branches are covered by existing `test_chunk_utils.py` pins.

## Implementation steps
1. **Phase 1: Helper accounting surface**
   - [ ] Add the optional `on_discarded` callback to `merge_text_items` and call it at the two existing drop sites (REQ-001; AC-1) (`scripts/rag/ingestion/chunk_utils.py`, row 1).
2. **Phase 2: Recording and wording**
   - [ ] Record the surfaced dropped total in `_chunk_code`, replace the diff-based recording, and update the comment and `_approx_discarded_block_count` docstring (REQ-002; AC-1) (`scripts/rag/ingestion/chunk_splitter.py`, row 2).
3. **Phase 3: Tests**
   - [ ] Add the dropped-items regression test for the blocks 5/30/5 sequence (REQ-003; AC-1, AC-2) (`tests/rag/ingestion/test_chunk_splitter.py`, row 3).
4. **Phase 4: Documentation**
   - [ ] Add the code-path dropped-items basis sentence to the discard-accounting wording (REQ-004; AC-3) (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`, row 4).
5. **Phase 5: Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py`, `uv run python tools/run_validation_gates.py`, `uv run lint-imports`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_utils.py` | AC-2 (pins green unmodified) |
| `scripts/rag/ingestion/chunk_splitter.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | new recording branch covered by the regression test |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | Manual review against the discard-accounting wording | `uv run python tools/run_validation_gates.py` | AC-3 |

## Risks
- **Risk**: adding a parameter to a settled helper could break positional test pins → **Mitigation**: the parameter is optional with a `None` default and all pins call positionally without it; targeted run confirms AC-2.
- **Risk**: `scripts/rag/ingestion/chunk_splitter.py` is close to the module-size gate (1,520 B headroom) → **Mitigation**: the change replaces an existing computation rather than adding a block; `check_module_size.py` at the gate confirms before commit; if it would exceed, fold the comment lines rather than grow the file.
- **Risk**: the behavior addition (separator-covered drops now recorded, previously silently skipped) changes what the log line shows for such runs → **Mitigation**: intended per the Issue's audit purpose; the test for the 5/30/5 sequence pins it; existing single-block pins unaffected.
- **Risk**: shared targets with the open plans 20261222-185632 and 20261222-175438 → **Mitigation**: judged compatible at Step 8b (different test classes, different docs sections, different code regions); no design contradiction, no dependency order required.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Helper accounting surface (`scripts/rag/ingestion/chunk_utils.py`) | Completed | — | 20261222-205946 |  |
| 2 | Phase 2: Recording and wording (`scripts/rag/ingestion/chunk_splitter.py`) | Completed | — | 20261222-211115 |  |
| 3 | Phase 3: Tests (`tests/rag/ingestion/test_chunk_splitter.py`) | Completed | — | 20261222-211115 |  |
| 4 | Phase 4: Documentation (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`) | Completed | — | 20261222-212217 |  |
| 5 | Phase 5: Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-195000_01_scripts_rag_ingestion_chunk_utils.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-195000_02_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-195000_04_docs_21_rag_rag_02_03_ingestion_pipeline-chunksplitter.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-190235
- **Evidence revision**: 76e90cad56be07777dfbbeec642225cd19d9668d
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | AI Implementation Instruction (surface the dropped items from the helper); the two drop sites confirmed in Step 2 (`scripts/rag/ingestion/chunk_utils.py:129` (`pieces`), `:146` (`result`)) | `scripts/rag/ingestion/chunk_utils.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_utils.py` | Confirmed by repository evidence |
| REQ-002 | Summary; the false exactness claim and the 3-vs-5 under-count confirmed in Step 2 | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-003 | Testing Expectations; the reproduction case added as the regression test | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes item 2; single-block pins stay green because a dropped item's length equals the old diff (`tests/rag/ingestion/test_chunk_splitter.py:1843` (`_discarded_chars`), `:1849` (`_discarded_chars`)) | `tests/rag/ingestion/test_chunk_splitter.py` | 3, 5 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; the discard-accounting wording names no code-path basis (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`), `:53` (`below_min_chunk`)) | `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | 4 | AC-3 | N/A: no test for docs prose | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-195000 -->
