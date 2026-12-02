# Plan: docs(adr-index): reconcile ADR-006 and ADR-008 verification summaries with matrix rows

## Goal
- Make the Pipeline Mapping Summary in `docs/10_adr/adr_01_index.md` agree with the individual Invariant Verification Matrix rows for ADR-006 and ADR-008, editing only the three manually maintained summary lines.

## Priority
High

## Scope
- **In-Scope**: the three Pipeline Mapping Summary lines in `docs/10_adr/adr_01_index.md` (line 257 `CI (pull request), confirmed`, line 258 `CI (pull request), Partial`, line 262 `Not verified`); editorial fixes of spelling, capitalization, punctuation, range notation, and status-case usage in the manually maintained summary only.
- **Out-of-Scope**: generated dependency graphs, authority graphs, intentional circular-reference blocks, and generator guard comments; adding the missing ADR-006 INV-17 test and implementing Agent Memory changes for ADR-008; changing any gate, evidence reference, cadence, or expected-evidence field; the apparent line-break behavior of generated sections (resolved as generator format, see Unknowns; deferred per the issue).
- **Depends on**:
  - `plans/20261201-193604_adrdocs002_adr-006-retention-registry.md` (`issues/20261201-174056_adrdocs002_adr-006-retention-registry.md`) — corrects the source ADR-006 first.
  - `plans/20261201-193957_adrdocs003_adr-008-eventbus-status.md` (`issues/20261201-174057_adrdocs003_adr-008-eventbus-status.md`) — corrects the source ADR-008 first.
  This Plan must be implemented after both, so the index is updated from the final source state.

## Background
Matrix rows confirmed in Step 2: ADR-006 INV-17 `Not verified` (line 208), INV-18 to INV-22 `Confirmed` (lines 209-213); ADR-008 INV-20, INV-21, INV-23 `Not verified` (lines 221, 222, 224), INV-22 `Partial` (line 223); ADR-008 INV-19 `Partial` (line 220). Summary line 262 reads "Not verified | ADR-006 INV-17 to INV-22; ADR-008 INV-20 to INV-23"; line 257 lists ADR-006 INV-02, INV-05, INV-09, INV-16 only; line 258 lists ADR-008 INV-19 but not INV-22. Six invariants appear under a status their own matrix rows contradict.

Step 2 resolved the issue's two unknowns:
- Guard comments in the index are only at lines 72-91, 101-134, and 140-153; lines 257, 258, and 262 lie outside any guard block, inside the hand-written Pipeline Mapping Summary (`tools/generate_adr_authority.py` docstring: the invariant matrix is hand-written and untouched).
- The apparent line-break defect is the generator's documented rendering: `render_intentional_cycles` (`tools/generate_adr_authority.py:144-165`) joins both directions' notes with ` | ` for reference-only pairs. `uv run python tools/generate_adr_authority.py --check` passes (exit 0, "No drift found", checked 2026-12-01), so the file matches the generator output; there is no file corruption. If it is considered a defect, it is a generator formatting decision, deferred per the issue.
- Baseline: `uv run python tools/check_adr_invariant_matrix.py` currently passes (exit 0, checked 2026-12-01). Its rules cover test-citation existence and the five body/index rules; it does not check the Pipeline Mapping Summary projection, so the summary-matrix comparison is manual.
- The Step 2 audit of the affected matrix rows found no typo: rows 208-213, 220-224 already state the statuses the summary must project, so no matrix row change is needed.

## Problem
Six invariants appear under a verification status that their own matrix rows contradict; readers who use the summary get a wrong projection of the matrix.

## Reason for Change
The summary is a projection of the matrix; a wrong projection misleads readers who use the summary. Priority High per the issue.

## Implementation Intent
- ADR-006: keep INV-17 under `Not verified`; add INV-18 to INV-22 to `CI (pull request), confirmed`; remove INV-18 to INV-22 from `Not verified`.
- ADR-008: add INV-22 to `CI (pull request), Partial`; keep INV-20, INV-21, and INV-23 under `Not verified`; remove INV-22 from `Not verified`.
- Expand every affected range to individual IDs when rewriting the three summary lines (the `Not verified` line must no longer use ranges for the affected ADRs because INV-22 moves out of the ADR-008 range).
- Editorial fixes in the manually maintained summary only.

## Requirements
- `REQ-001`: Rewrite line 262 so the `Not verified` stage covers ADR-006 INV-17 and ADR-008 INV-20, INV-21, INV-23 as individual IDs; ADR-006 INV-18 to INV-22 and ADR-008 INV-22 no longer appear under `Not verified`.
- `REQ-002`: Add ADR-006 INV-18, INV-19, INV-20, INV-21, and INV-22 (individual IDs) to line 257, `CI (pull request), confirmed`.
- `REQ-003`: Add ADR-008 INV-22 to line 258, `CI (pull request), Partial`, keeping ADR-008 INV-19.
- `REQ-004`: Compare each affected ID with its matrix row (lines 208-213, 220-224) and confirm every affected invariant has exactly one verification-status classification; change an individual matrix row only when a direct typo prevents it from matching its documented status — the Step 2 audit found none, so no matrix row is changed by this Plan.
- `REQ-005`: Correct spelling, capitalization, punctuation, range notation, and status-case usage in the manually maintained summary only.
- `REQ-006`: Do not hand-edit generated blocks or guard comments; do not change a gate, an evidence reference, a cadence, or an expected-evidence field; preserve Markdown structure and front matter; run the checkers in the Validation plan and report results.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b validation passed for every row; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | Modify: rewrite the three manually maintained Pipeline Mapping Summary lines (257, 258, 262); editorial fixes in the summary only | The summary contradicts its own matrix rows 208-213 and 220-224 for six invariants | `REQ-001`–`REQ-006` / `AC-001`–`AC-005` | Lines 257, 258, 262 and matrix rows 208-213, 220-224 confirmed in Step 2; guard blocks confirmed at `:72-91,101-134,140-153`, so the three lines are in the manual part (Step 2); baseline `check_adr_invariant_matrix.py` exit 0 and `generate_adr_authority.py --check` exit 0 recorded in Step 2 | N/A: no Python target; matrix-row test citations (e.g. `tests/eventbus/test_eventbus_retention.py`, `tests/eventbus/test_eventbus_health.py`, `tests/tools/test_no_eventbus_jsonl_paths.py`) are reference only, not run or changed | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` (matrix section) | The Invariant Verification Matrix rows 208-213 and 220-224 are the source the summary must project; the same file is the target | `docs/10_adr/adr_01_index.md` / `REQ-004` |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Final source state after the `adrdocs002` Plan; the index rows project it | `docs/10_adr/adr_01_index.md` / `REQ-001`, `REQ-002` |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Final source state after the `adrdocs003` Plan; the index rows project it | `docs/10_adr/adr_01_index.md` / `REQ-001`, `REQ-003` |
| `tools/generate_adr_authority.py` | Check-mode gate evidence and the documented ` | ` join behavior for reference-only cycle pairs (`:144-165`) | `docs/10_adr/adr_01_index.md` / `REQ-006` |
| `tools/check_adr_invariant_matrix.py` | Confirms the tool checks citations and the five rules but not the summary projection, so `REQ-004` comparison is manual | `docs/10_adr/adr_01_index.md` / `REQ-004` |

## Acceptance Criteria
- `AC-001`: ADR-006 INV-17 is under `Not verified`; ADR-006 INV-18 to INV-22 are under `CI (pull request), confirmed` (`REQ-001`, `REQ-002`).
- `AC-002`: ADR-008 INV-22 is under `CI (pull request), Partial`; ADR-008 INV-20, INV-21, and INV-23 remain under `Not verified` (`REQ-001`, `REQ-003`).
- `AC-003`: Every affected invariant has exactly one verification-status classification, and the summary matches the matrix rows (`REQ-004`).
- `AC-004`: Generated guard blocks are unchanged, and the Markdown stays valid (`REQ-006`).
- `AC-005`: No gate, evidence reference, cadence, or expected-evidence field is changed (`REQ-006`).

## Tests
- `T-001`: Compare each affected ID with its matrix row and confirm one classification per ID (`REQ-004`).
- `T-002`: Inspect the diff to confirm no generated section changed (`REQ-006`).
- `T-003`: Run `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/generate_adr_authority.py --check`, `uv run python tools/check_adr_structure.py`, and `uv run python tools/run_validation_gates.py`; report each result (`REQ-006`).
- `T-004`: Confirm the guard comments still enclose exactly the three generated blocks and that lines 257, 258, 262 remain outside them (`REQ-006`).

## Documentation Impact
N/A: this Plan's target file is itself the documentation change; no other document requires updating.

## Assumptions
- The affected matrix rows need no typo fix; confirmed by the Step 2 audit (rows 208-213, 220-224 state the statuses to be projected) — re-confirmed at implementation time against the final source state of ADR-006 and ADR-008.
- The summary lines remain outside the guard blocks after the edit — falsifiable by `T-004` and `generate_adr_authority.py --check`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the apparent line-break defect in a generated section comes from the file or from `tools/generate_adr_authority.py` | None remaining: `render_intentional_cycles` (`tools/generate_adr_authority.py:144-165`) documents joining both directions' notes with ` | ` for reference-only pairs, and `--check` passes (exit 0, no drift, 2026-12-01), so the file equals the generator output — the behavior is generator format, not file corruption | Resolved from tool source and the `--check` run in Step 2; deferred per the issue if it is treated as a formatting defect | False |
| UNK-02 | Whether the summary lines are in the manual part or in a generated block | None remaining: guard comments found only at `:72-91,101-134,140-153`; lines 257, 258, 262 are in the hand-written Pipeline Mapping Summary (`generate_adr_authority.py` docstring `:22-25`; re-read in the procedure pass) | Resolved in Step 2; re-check guard comments before editing per the issue's instruction | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Projection-only change: each edited summary line is rewritten from the status already recorded in its matrix row; no status is invented or moved by judgment. The ` | ` generator format stays as is because the generator documents it. No design decision is left open.

## Implementation steps
1. **Phase 0: Pre-edit guard check** (REQ-006; `docs/10_adr/adr_01_index.md`)
   - [ ] Check the guard comments around lines 257, 258, 262; stop and report if any needed line lies inside a generated block (`REQ-006`; `docs/10_adr/adr_01_index.md`).
2. **Phase 1: Rewrite the three summary lines** (REQ-001, REQ-002, REQ-003; `docs/10_adr/adr_01_index.md`)
   - [ ] Rewrite lines 257, 258, 262 as specified, expanding every affected range to individual IDs (`REQ-001`, `REQ-002`, `REQ-003`; `docs/10_adr/adr_01_index.md`).
3. **Phase 2: Matrix comparison and editorial pass** (REQ-004, REQ-005; `docs/10_adr/adr_01_index.md`)
   - [ ] Compare each affected ID with its matrix row (T-001); confirm one classification per ID; change a matrix row only for a direct typo (none found in Step 2) (`REQ-004`; `docs/10_adr/adr_01_index.md`).
   - [ ] Editorial fixes in the manually maintained summary only.
4. **Phase 3: Verification** (REQ-006; `docs/10_adr/adr_01_index.md`)
   - [ ] Run `T-002` diff inspection, `T-003` checkers, and `T-004` guard check; report each result (`REQ-006`; `docs/10_adr/adr_01_index.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_01_index.md` | Manual comparison | `T-001` ID-by-ID comparison with matrix rows 208-213, 220-224 | Summary matches the matrix; one classification per affected ID |
| `docs/10_adr/adr_01_index.md` | Generated-block drift gate | `uv run python tools/generate_adr_authority.py --check` | Pass (exit 0); guard blocks unchanged |
| `docs/10_adr/adr_01_index.md` | Matrix citation gate | `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0); baseline passed in Step 2 |
| `docs/10_adr/adr_01_index.md` | ADR structure gate | `uv run python tools/check_adr_structure.py` | Pass (exit 0) |
| `docs/10_adr/adr_01_index.md` | Path-keyed gates for the changed docs file | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Risks
- **Risk**: editing a summary line could be mistaken for hand-editing a generated block → **Mitigation**: guard comments confirmed in Step 2 (lines 257, 258, 262 are in the manual part); `T-004` and `generate_adr_authority.py --check` re-confirm at implementation time; stop and report if a needed line lies inside a generated block.
- **Risk**: implementing this Plan before `adrdocs002` or `adrdocs003` would project an uncorrected source state → **Mitigation**: execute in plan order 002 → 003 → 004; compare against the final source state at implementation time.
- **Risk**: expanding ranges inconsistently could leave an affected ID under two classifications or none → **Mitigation**: `T-001` checks exactly one classification per affected ID.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 0: pre-edit guard check (`docs/10_adr/adr_01_index.md`) | Completed | — | 20261202-091804 |  |
| 2 | Phase 1: rewrite the three summary lines (`docs/10_adr/adr_01_index.md`) | Completed | — | 20261202-091804 |  |
| 3 | Phase 2: matrix comparison and editorial pass (`docs/10_adr/adr_01_index.md`) | Completed | — | 20261202-091804 |  |
| 4 | Phase 3: verification (`docs/10_adr/adr_01_index.md`) | Completed | — | 20261202-091804 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at plan generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-211650_01_docs_10_adr_adr_01_index.md.md | 1,2,3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-174058_adrdocs004_adr-index-summary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-194319
- **Evidence revision**: e095552dd1b33e625d64d60aeb621ed9f4705751
- **Related target files**: `docs/10_adr/adr_01_index.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; matrix rows 221-224 and summary line 262 confirmed (Step 2) | `docs/10_adr/adr_01_index.md` | 2 | AC-001, AC-002 | T-001 | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; summary line 257 and matrix rows 209-213 confirmed (Step 2) | `docs/10_adr/adr_01_index.md` | 2 | AC-001 | T-001 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; summary line 258 and matrix row 223 confirmed (Step 2) | `docs/10_adr/adr_01_index.md` | 2 | AC-002 | T-001 | Confirmed by repository evidence |
| REQ-004 | Required Changes; Step 2 audit found no matrix-row typo | `docs/10_adr/adr_01_index.md` | 3 | AC-003 | T-001 | Confirmed by repository evidence |
| REQ-005 | Required Changes | `docs/10_adr/adr_01_index.md` | 3 | AC-003 | T-001 | Explicit in issue |
| REQ-006 | Constraints; guard blocks and check-mode gate confirmed (Step 2) | `docs/10_adr/adr_01_index.md` | 1, 4 | AC-004, AC-005 | T-002, T-003, T-004 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-211650 -->
