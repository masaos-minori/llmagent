# docs(adr-index): reconcile ADR-006 and ADR-008 verification summaries with matrix rows

## Priority
High

## Summary
In `docs/10_adr/adr_01_index.md`, make the Pipeline Mapping Summary agree with the individual Invariant Verification Matrix rows for ADR-006 and ADR-008. Documentation only; generated blocks stay untouched.

## Background
Evidence (Explicit in docs, 2026-12-01):
- Matrix rows: ADR-006 INV-17 is `Not verified` (line 208) and INV-18 to INV-22 are `Confirmed` (lines 209-213); ADR-008 INV-22 is `Partial` (line 223) and INV-20, INV-21, and INV-23 are `Not verified` (lines 221, 222, 224).
- Summary: line 262 reads "Not verified | ADR-006 INV-17 to INV-22; ADR-008 INV-20 to INV-23"; line 257 (`CI (pull request), confirmed`) lists ADR-006 INV-02, INV-05, INV-09, and INV-16 only; line 258 (`CI (pull request), Partial`) lists ADR-008 INV-19 but not INV-22.

## Problem
Six invariants appear under a verification status that their own matrix rows contradict.

## Reason for Change
The summary is a projection of the matrix; a wrong projection misleads readers who use the summary. The edit must follow the corrections of `adrdocs002` and `adrdocs003` so that the index is updated from the final source state.

## Implementation Intent
- ADR-006: keep INV-17 under `Not verified`; add INV-18 to INV-22 to `CI (pull request), confirmed`; remove INV-18 to INV-22 from `Not verified`.
- ADR-008: add INV-22 to `CI (pull request), Partial`; keep INV-20, INV-21, and INV-23 under `Not verified`; remove INV-22 from `Not verified`.
- Correct spelling, capitalization, punctuation, range notation, and status-case usage in the manually maintained summary only.

## Target Files or Areas
- `docs/10_adr/adr_01_index.md` (the manually maintained Pipeline Mapping Summary only)

## Required Changes
- Edit the three summary lines as above, after expanding every affected range to individual IDs and comparing each with the matrix.
- Change an individual matrix row only when a direct typo prevents it from matching its documented status.

## Constraints
- Do not hand-edit generated dependency graphs, authority graphs, intentional circular-reference blocks, or generator guard comments (`<!-- AUTO-GENERATED ... -->`).
- Do not change a gate, an evidence reference, a cadence, or an expected-evidence field.
- Preserve Markdown structure and front matter.

## Acceptance Criteria
- ADR-006 INV-17 is under `Not verified`; ADR-006 INV-18 to INV-22 are under `CI (pull request), confirmed`.
- ADR-008 INV-22 is under `CI (pull request), Partial`; ADR-008 INV-20, INV-21, and INV-23 remain under `Not verified`.
- Every affected invariant has exactly one verification-status classification, and the summary matches the matrix rows.
- Generated guard blocks are unchanged, and the Markdown stays valid.

## Testing Expectations
- Compare each affected ID with its matrix row, and confirm one classification per ID.
- Inspect the diff to confirm no generated section changed.
- Run `tools/check_adr_invariant_matrix.py`, `tools/generate_adr_authority.py` in its check mode (to confirm the generated blocks still match), `tools/check_adr_structure.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- Adding the missing ADR-006 INV-17 test and implementing Agent Memory changes for ADR-008.
- Changing any gate, evidence reference, cadence, or expected-evidence field.
- Fixing the apparent line-break behavior of generated sections: it is deferred until the raw guarded file and the generator output are inspected (see Unresolved Questions).

## Dependencies
- Depends on: issues/20261201-174056_adrdocs002_adr-006-retention-registry.md and issues/20261201-174057_adrdocs003_adr-008-eventbus-status.md, which correct the source ADRs first.

## Unresolved Questions
- 不明: whether the apparent line-break defect in a generated section of the index comes from the file or from `tools/generate_adr_authority.py`. No issue is filed for it; if it comes from the generator it is a code issue, not a documentation-only correction.
- 不明: whether the two other summary categories (`CI (pull request), confirmed` and `Partial`) are in the manual part of the file or in a generated block; the implementer checks the guard comments before editing and reports if a line lies inside a generated block.

## AI Implementation Instruction
- Edit only manually maintained summary lines; check the guard comments around each line first.
- Stop and report if a needed line lies inside a generated block.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-174058
- **Related target files**: `docs/10_adr/adr_01_index.md`
