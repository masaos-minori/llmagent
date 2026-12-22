# Plan: Normalize the Japanese emit-path tail to None like the other flush sites

## Goal
- Make the Japanese merge normalize an empty normalized buffer to `None` at every flush site, so the pair contract stated in the module's docstrings holds inside the module instead of only at the payload boundary.

## Priority
Low

## Scope
- **In-Scope**: one expression change in `emit_and_overlap`; a pin for the emit-path pair shape; a note that the payload boundary keeps its coercion unchanged.
- **Out-of-Scope**: the normalized-token integrity of overlap tails (the Issue's Out-of-Scope); the payload schema; the Japanese `min_chunk` drop recording (the chunkrev001 plan in this batch owns it); changing `append_item`'s internal `""` working values.
- **Dependencies**: plan 20261217-185450 chunkrev003 accumulate-unused-parameters (closed, landed) — the callback-shape work this consistency fix follows. No `Depends on` bullets needed for closed plans; the overlap on `tests/rag/ingestion/test_chunk_splitter.py` with the open plan 20261222-185632 is judged compatible (Assumptions).

## Background
- `scripts/rag/ingestion/chunk_japanese.py` `emit_and_overlap` (`scripts/rag/ingestion/chunk_japanese.py:165` (`emit_and_overlap`)) appends `(buf[0], buf[1])` verbatim (`scripts/rag/ingestion/chunk_japanese.py:170` (`result`)), while the other three flush sites normalize: `place_oversized` (`scripts/rag/ingestion/chunk_japanese.py:149` (`place_oversized`), `scripts/rag/ingestion/chunk_japanese.py:157` (`buf`)), `short_tail` (`scripts/rag/ingestion/chunk_japanese.py:181` (`short_tail`), `scripts/rag/ingestion/chunk_japanese.py:190` (`result`)), and `finalize_buffer` (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`), `scripts/rag/ingestion/chunk_japanese.py:200` (`result`)). Step 2 confirms the asymmetry at `76e90cad56be07777dfbbeec642225cd19d9668d`.
- The pair contract is stated in two docstrings: `_split_into_ja_sentences` maps an empty normalized result to `None` (`scripts/rag/ingestion/chunk_japanese.py:85` (`_split_into_ja_sentences`)) and `_merge_ja_sentence_pairs` says empty normalized results (`None`) are preserved and surfaced as NULL (`scripts/rag/ingestion/chunk_japanese.py:117` (`_merge_ja_sentence_pairs`)). Inside `append_item` (`scripts/rag/ingestion/chunk_japanese.py:130` (`append_item)`) both `None` values become `""`, so a buffer built only from stopword-only sentences has `""` as its normalized element and the emit path surfaces `""`.
- The only thing that repairs it today is the payload boundary: `ChunkSplitter._build_chunk_payload` writes `"normalized_content": norm_content or None` (`scripts/rag/ingestion/chunk_splitter.py:664` (`norm_content`); the Japanese triples come straight from the pairs at `scripts/rag/ingestion/chunk_splitter.py:530` (`norm`). So stored output is unaffected, while the in-memory pair shape is not what the docstrings say.
- Pins: `TestJapaneseMergeRetention` (`tests/rag/ingestion/test_chunk_splitter.py:513` (`TestJapaneseMergeRetention`)) asserts `all(n is None for _, n in chunks)` for stopword-only inputs, and the only pin asserting an empty-string normalized value is on the heading path (`tests/rag/ingestion/test_chunk_splitter.py:2311` (`normalized`)), which the change does not touch. Step 2 grep finds no pin that asserts `""` for a Japanese pair, so the change breaks nothing.

## Problem
- An internal invariant stated in docstrings does not hold at one production site inside the module that states it: a caller of `_merge_ja_sentence_pairs` that trusts the documented `str | None` shape receives `""`.

## Reason for Change
- The docstring is the contract for the module's own pair shape; leaving one flush site unnormalized means the contract is enforced only by a downstream coercion that a future caller may not use.

## Implementation Intent
- Use `buf[1] or None` in `emit_and_overlap` so all four flush sites normalize identically (the recommended option of the Issue's two alternatives); keep `append_item`'s internal working values and the payload-boundary coercion unchanged; pin the emit-path shape with one test.

## Requirements
- `REQ-001`: `emit_and_overlap` appends the normalized element as `buf[1] or None`, matching the other three flush sites; `append_item` and the other flush sites are unchanged.
- `REQ-002`: a test pins the documented shape: merging stopword-only (`None`) pairs emits a pair whose normalized element is `None`, not `""`.
- Constraint: stored output is unchanged — `ChunkSplitter._build_chunk_payload` keeps its `or None` coercion (`scripts/rag/ingestion/chunk_splitter.py:664` (`norm_content`), which is not a modification target; behavior-preserving for stored output; existing chunk tests stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify: `emit_and_overlap` flush normalizes the normalized element with `buf[1] or None` | The Issue's consistency defect: the only flush site that does not normalize | REQ-001; AC-1 | `scripts/rag/ingestion/chunk_japanese.py:170` (`result`), `:157` (`buf`), `:190` (`result`), `:200` (`result`) (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify: one pin in `TestJapaneseMergeRetention` for the emit-path pair shape | Required Changes item 1 plus the Issue's Testing Expectations | REQ-002; AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py:513` (`TestJapaneseMergeRetention`) is the pair-shape home; `:2311` (`normalized`) is the only empty-string pin and is on the heading path (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Payload boundary keeps its `or None` coercion (`scripts/rag/ingestion/chunk_splitter.py:664` (`norm_content`); Japanese triples pass pairs through unchanged (`scripts/rag/ingestion/chunk_splitter.py:530` (`norm`)) — reference only, not modified | Constraint; AC-1 |
| `plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` | The callback-shape work this consistency fix follows | Reason for Change |

## Acceptance Criteria
- AC-1 (REQ-001, Constraint): all four flush sites normalize identically; stored `normalized_content` for the stopword-only case is unchanged (`None`), verified by the payload-boundary pin.
- AC-2 (REQ-002): `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py` stay green, including the new pin.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py` (Issue Testing Expectations). No full-suite run.
- New test: one pin in `TestJapaneseMergeRetention` asserting the normalized element is `None` for a merged stopword-only pair on the emit path (REQ-002); the issue allows no new test, so this pin exists only to hold the newly enforced invariant.

## Documentation Impact
- N/A: no doc requires updating. The pair contract is already stated in the module docstrings and the docs' normalized-content description matches the unchanged stored output; the Issue expects no documentation change.

## Assumptions
- Step 8b overlap judgment: the post-freeze check reports two overlaps. `scripts/rag/ingestion/chunk_japanese.py` with the open plan 20261222-185632 (chunkrev001): that plan adds a hook call in `finalize_buffer`'s empty-`result` branch (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer)`), `scripts/rag/ingestion/chunk_japanese.py:201` (`result)`), while this Plan changes `emit_and_overlap` (`scripts/rag/ingestion/chunk_japanese.py:170` (`result`)) — different callbacks, no contradiction. `tests/rag/ingestion/test_chunk_splitter.py` with the open plans 20261222-185632 and 20261222-190235: the three plans add tests to three different classes (`TestDiscardOwnership`, the dropped-items arithmetic test, `TestJapaneseMergeRetention`). Judged compatible; no design contradiction, no dependency order required.
- Owner decision recorded per the memo1 policy with the recommended option: normalize at the flush site rather than restate the docstrings around a single coercion point. Rationale: the docstrings already state the `None` contract, so enforcing it at the fourth site changes no contract; the alternative would weaken a stated invariant to match one site. This is an assumption to confirm, not a resolved fact.
- The change is behavior-preserving for stored output only; the in-memory pair shape for a stopword-only merged buffer changes from `""` to `None`. No current consumer distinguishes the two (the payload boundary already did the coercion), which is why no existing pin breaks.
- `append_item` keeps its `""` working values: the normalization is applied at flush, not inside the accumulator.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Normalize at every flush site versus restate the docstrings with a single coercion point — the owner decision | Owner intent is not in the repository | Owner confirmation; the recommended option (normalize at the flush site) proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Low (one expression in one callback; consumers are the module plus tests, checked in Step 3) | 2 | High (95% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path classification (Step 3): Path A — two target files, no public or runtime-facing interface change, no schema change. The pair shape is internal to the module and its tests; `ChunkSplitter` consumes the pairs but is not modified.
- Consumer scan (Path A, trigger: shared pair contract): `_merge_ja_sentence_pairs` callers are `_chunk_japanese` (`scripts/rag/ingestion/chunk_japanese.py:78` (`_chunk_japanese`)) and the tests; `chunk_splitter.py` passes the pairs through to triples (`scripts/rag/ingestion/chunk_splitter.py:530` (`norm`) and `scripts/rag/ingestion/chunk_splitter.py:440` (`pairs`)); no `tools/`, `db/`, or `mcp_servers/` consumer reads the pair normalized element. No consumer change required.
- Predictable fallout check: `scripts/rag/ingestion/chunk_japanese.py` is 9,417 B against the 32,768 B size gate (headroom 23,351 B); the change replaces one expression, so the gate stays green — confirm at the gate run. Pins that must stay green are listed in Background; no `inspect.getsource` pins on `chunk_japanese.py` (Step 2 grep). The docs quality gate is not applicable (no docs change).
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `76e90cad56be07777dfbbeec642225cd19d9668d` (one run for the batch, idempotent-command rule): filtered suite 0 failed, 20326 passed, 1 skipped; overall `scripts/` coverage 97%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` line (the modified expression is executed by the new pin).

## Implementation steps
1. **Phase 1: Flush-site normalization**
   - [ ] Change `emit_and_overlap` to append `buf[1] or None` (REQ-001; AC-1) (`scripts/rag/ingestion/chunk_japanese.py`, row 1).
2. **Phase 2: Tests**
   - [ ] Add the emit-path pair-shape pin in `TestJapaneseMergeRetention` (REQ-002; AC-1, AC-2) (`tests/rag/ingestion/test_chunk_splitter.py`, row 2).
3. **Phase 3: Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` and `tests/rag/ingestion/test_chunk_utils.py`, `uv run python tools/run_validation_gates.py`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `tests/rag/ingestion/test_chunk_splitter.py` | Targeted pytest | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_chunk_utils.py` | AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | changed expression covered by the new pin |

## Risks
- **Risk**: the in-memory pair shape changes (`""` to `None`) for stopword-only merged buffers, so a consumer that compares equality against `""` would break → **Mitigation**: Step 2 grep found no such consumer or pin; the payload boundary already produced the same stored value, so no observable output change.
- **Risk**: shared test home with the open plan 20261222-185632 → **Mitigation**: judged compatible at Step 8b (different test classes); no dependency order required.
- **Risk**: if the owner chooses the docstring-restatement option instead (UNK-01), the code change is withdrawn and only the docstrings change → **Mitigation**: the assumption is recorded with the recommended option; the test pin would then assert the documented single-coercion behavior instead.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Flush-site normalization (`scripts/rag/ingestion/chunk_japanese.py`) | Completed | — | 20261222-211435 |  |
| 2 | Phase 2: Tests (`tests/rag/ingestion/test_chunk_splitter.py`) | Completed | — | 20261222-211435 |  |
| 3 | Phase 3: Verification | Completed | — | 20261222-211435 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-200147_01_scripts_rag_ingestion_chunk_japanese.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-052002_chunkrev003_ja-buffer-none-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-190904
- **Evidence revision**: 76e90cad56be07777dfbbeec642225cd19d9668d
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_splitter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; the asymmetry is confirmed in Step 2 (`scripts/rag/ingestion/chunk_japanese.py:170` (`result`)) | `scripts/rag/ingestion/chunk_japanese.py` | 1 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Testing Expectations; Step 2 finding: no existing pin asserts `""` for a Japanese pair (`tests/rag/ingestion/test_chunk_splitter.py:2311` (`normalized`) is the heading path) | `tests/rag/ingestion/test_chunk_splitter.py` | 2, 3 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-200147 -->
