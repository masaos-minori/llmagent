## Goal
Make the Step 7 scope sentence name the sections of `rules/workflow-lifecycle.md` that the workflow actually uses, with a net size of zero or less (`REQ-003`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two-line sentence in Step 7 that begins `rules/workflow-lifecycle.md` is scoped to ...`.
- Not in scope: Step 0 (which keeps listing the rules file) and every other Step 7 line.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- The workflow uses three sections of the rules file: Target Validation (Step 1), Plan Amendment Approval Classes (cited in the Allowed file operations section), and the Correction-and-Recheck Cycle Bound (Step 3b); the current sentence names only two.
- Baseline ceiling 41471 B equals the current size (headroom 0 B). The replacement text below is 9 B shorter than the original (223 B against 232 B, measured when the Plan was written).
- The file has the highest churn of the Plan's targets (30 commits in 30 days): re-read it immediately before the edit and base the old string on the current text.

## Design decisions
- Name the three used sections and keep "Archival Move and Plan Freeze rules do not apply" so the scope reads as one consistent statement.

## Alternatives considered
N/A: a one-sentence rewrite specified by the Plan; no step label is added for the Plan Amendment section because it sits under Allowed file operations, not a Step.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
1. Replace the two lines `` `rules/workflow-lifecycle.md` is scoped to `issue-to-plan`/`plan-to-impl-procedure`: its Archival Move and Plan Freeze rules do not apply here; only Target Validation (Step 1) and the `` / `Correction-and-Recheck Cycle Bound (Step 3b) do.` with `` `rules/workflow-lifecycle.md` applies here only through Target Validation (Step 1), Plan Amendment Approval Classes and the `` / `Correction-and-Recheck Cycle Bound (Step 3b); its Archival Move and Plan Freeze rules do not apply.`.

### Method
- One `Edit` call with the exact two-line old string (it occurs once, in Step 7 before the sentence "Moving a procedure ... is the mistake this rule prevents.").

### Details
- Measure with `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md` before and after: the size must be at most 41471 B and the ceiling in `tools/check_skill_size_baseline.txt` must not change.
- If the measured result is larger than the original, shorten the replacement (for example drop "only") until the net size is zero or less; do not raise the ceiling.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md` (size at or below the ceiling).
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).

## Completion criteria
- Step 7 and Step 0 agree on which sections of the rules file apply, the file is not larger than before, and the checks pass.

## Out of Scope
- Step 0's load list (a separate Plan reduces loads); any other Step 7 content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: `skills/code-implementation/workflow.md`; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-163750 | 20261202-163750 | end-of-batch full suite 17393 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-003`, `REQ-007` (scope statement consistent; ceiling not exceeded)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `skills/code-implementation/workflow.md`
