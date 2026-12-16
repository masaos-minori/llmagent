## Goal
- Pass `rrf_k=` at the ten default-omitting `RagScorer.rrf_merge(` sites in `tests/rag/test_rag_repository.py`, choosing values that keep every existing numeric assertion's expected value intact (REQ-004, REQ-007).

## Scope
**Release unit**: single-owner declarations

## Assumptions
- Verified at HEAD 146f02001: the RRF block holds twelve `rrf_merge(` calls - six single-line default-omitting calls at `:315,321,327,332,346,365`, four multi-line default-omitting calls at `:371,378,386,395`, and the two explicit `rrf_k=10` sites at `:338` and `:409` with the hand-computed comment at `:410`; `rg -c "rrf_merge\("` is 12 and `rg -c "rrf_k"` is 3. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-090628_piprev006_delete-dead-utils-vocabulary.md` phase 3 deletes `TestCosineSim` and its section comment (`:268-306`) from this file, shifting every line number recorded above. That Plan is Frozen and archived but its phase is unexecuted, so all ten sites must be re-located by content after it lands (Plan `Depends on` bullet 2).
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: the gate is satisfied - piprev006 phase 3 landed in commit `deff26f6b`, shifting every recorded number by exactly -42. Re-located by content and confirmed: six single-line default-omitting calls at `:273,279,285,290,304,323`, four multi-line default-omitting call heads at `:329,336,344,353`, the two explicit `rrf_k=10` sites at `:296` and `:367` with the hand-computed comment at `:368-369`; `rg -c "rrf_merge\("` is 12 and `rg -c "rrf_k"` is 3. Baseline: 62 cases collected.
- The four multi-line call heads carry the keyword on the following line, which is why AC-4 counts `rg -c "rrf_k"` (12 calls plus the `:410` comment rising from 3 to 13) instead of the Issue's single-line `rg -v "rrf_k"` form (Plan AC-4).
- Value choice: every default-omitting call's HEAD expectations were produced under `k = 60`, so passing `rrf_k=60` at all ten sites keeps every `pytest.approx` expectation and ordering assertion byte-for-byte valid (REQ-007; Plan Tests section).

## Design decisions
- Explicit `60` at all ten sites rather than varied values: the block's expectations were computed under the default, and `60` makes the previously implicit constant visible without changing any outcome - the single-owner intent of the whole Plan (REQ-007).
- The two `rrf_k=10` sites and the hand-computed comment stay as they are: the `10` there is a deliberate small-k demonstration, not the removed default (Plan Tests section).

## Alternatives considered
- Choosing varied small `k` values per site - rejected: each choice would re-verify the hand-computed expectations, and the Plan's mitigation for the risk of silently weakening an assertion is to keep the recorded values (Plan Risk 4).
- Deleting the numeric assertions and asserting order only - rejected: the four multi-line signal tests are the settled output-shape record from `issues/done/20261108-131010_ragrev006_rrf-merge-drops-signals.md` (Plan Historical analysis).

## Implementation
### Target file
`tests/rag/test_rag_repository.py`

### Procedure
1. Plan Phase 3 (commit 2): after the Frozen `piprev006` phase 3 deletion lands, re-read the RRF block and locate the ten default-omitting calls by content - six single-line calls and four multi-line calls; add `rrf_k=60` to each (multi-line heads gain the keyword on the following line, matching the `:409` style already in the block) (REQ-004, REQ-007; AC-4).
2. Leave the two `rrf_k=10` calls, the hand-computed comment, and every numeric assertion in the file byte-identical (REQ-007).
3. The `rrf_merge` signature change (seq 03) rides in the same commit, so the file never fails to collect (Plan Release units).

### Method
- Content-anchored site updates (the call expressions and their surrounding asserts), because the cited line numbers drift after the gated deletion; after the commit run `rg -n "RagScorer\.rrf_merge\(" tests/rag/test_rag_repository.py` (12) and `rg -c "rrf_k" tests/rag/test_rag_repository.py` (13) (AC-4).

### Details
- The rest of the file - repository retrieval tests and any surviving helper tests - stays untouched (REQ-009).
- No new test symbol in this file; only call-site arguments change.

## Compatibility considerations
- AC-4 pins both counts (12 call sites all carrying `rrf_k`; `rrf_k` line count 13), which replaces the Issue's unexecutable "no match" check (Plan Assumptions, AC scoping).
- `uv run pytest tests/rag/test_rag_repository.py -q` stays at 69 collected with every expected value identical to HEAD - the executable proof that no assertion was weakened (Plan Validation plan).
- After the gated `piprev006` phase 3 lands, the block's `:268-306` region is gone; the content anchors (`rrf_merge(`, `rrf_k=10`, the hand-computed comment) are stable against that deletion (Plan Assumptions, re-locate by content).

## Security considerations
- N/A for behavior: the calls exercise the unchanged merge body (REQ-004).

## Rollback considerations
- The ten call-site edits revert with the seq 02/03 commit unit; without seq 03 they would fail collection, which is why they are one commit (Plan Release units).

## Validation plan
- `uv run pytest tests/rag/test_rag_repository.py -q` green, 69 collected, numeric assertions unchanged (Plan Validation plan).
- `rg -n "RagScorer\.rrf_merge\(" tests/rag/test_rag_repository.py` reports 12 and `rg -c "rrf_k"` reports 13 (AC-4).
- `uv run pytest tests/rag/test_rag_repository.py tests/rag/test_rag_stages.py tests/rag/test_rag_pipeline_stage.py tests/rag/test_fusion_mode_diagnostics.py -q` green after the commit (Plan Tests regression sets).

## Completion criteria
- All twelve `rrf_merge` calls carry an explicit `rrf_k`, the two `rrf_k=10` sites and the hand-computed comment are untouched, every numeric assertion passes with its HEAD expected value, and both AC-4 counts hold (REQ-004, REQ-007; AC-4).

## Out of Scope
- The `rrf_merge` signature (seq 03); the `TestCosineSim` deletion `piprev006` phase 3 performs before this row executes; `_min_signal` and `MergedHit` assertions (Plan Scope Out-of-Scope); `tests/rag/test_rag_pipeline_stage.py:249,259` (already explicit).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the ten default-omitting call sites after the gated deletion and pass `rrf_k=60` at each in the commit-2 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-007; AC-4; Gated: plans/done/20261215-090628_piprev006_delete-dead-utils-vocabulary.md phase 3 - deletes TestCosineSim and shifts every cited line in this file executed in commit 0e57129b3; gates green at Plan Phase 6 |
| 2 | Run the four-suite acceptance set and both AC-4 rg counts (Plan Phases 3, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-4 executed in commit 0e57129b3; gates green at Plan Phase 6 |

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
- **Requirement ID**: REQ-004, REQ-007
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `tests/rag/test_rag_repository.py`
