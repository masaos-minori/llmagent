## Goal
Make the Toolchain fallback sentence cite `rules/skill-runtime.md` for the Tool availability guard, with a net size of zero or less because the file sits at its ceiling (`REQ-001`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one sentence "Re-check on each host. If the correct check fails, apply ... Tool availability guard ...".
- Not in scope: the `skills/DESIGN.md` citations of "Confidence levels" later in the file, which are correct.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Baseline ceiling 30767 B equals the current size (headroom 0 B); the replacement of `skills/DESIGN.md` by `rules/skill-runtime.md` adds 6 B, so the clause " and use the fallback" (21 B) is dropped in the same sentence for a net change of -15 B.
- The table that follows the sentence lists the fallback per missing tool, and the guard itself states the fallback, so the dropped clause adds no instruction.

## Design decisions
- Drop " and use the fallback" instead of shortening another sentence, so the edit stays inside one sentence.

## Alternatives considered
N/A: a one-sentence fix; the byte accounting is fixed by the Plan.

## Implementation
### Target file
`skills/python-debug-root-cause/workflow.md`

### Procedure
1. Replace the two lines `If the correct check fails, apply `skills/DESIGN.md` Tool availability` / `guard and use the fallback, recording the check as `Needs confirmation` when the fallback` with `If the correct check fails, apply `rules/skill-runtime.md` Tool availability` / `guard, recording the check as `Needs confirmation` when the fallback`.
2. Leave the following line `gives weaker evidence:` and the table unchanged.

### Method
- One `Edit` call with the exact two-line old string (it occurs once).

### Details
- Measure before and after with `uv run python tools/check_skill_size.py --headroom skills/python-debug-root-cause/workflow.md`: the size must be 30752 B or lower and the ceiling must stay 30767 B (do not run `--update-baseline`).
- The other `skills/DESIGN.md` mentions in the file name "Confidence levels", which exists in `skills/DESIGN.md`; leave them.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/python-debug-root-cause/workflow.md` (size at or below the ceiling).
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).

## Completion criteria
- The sentence cites `rules/skill-runtime.md`, the file is not larger than before, and the checks pass.

## Out of Scope
- Any other sentence of the file; the baseline file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: skills/python-debug-root-cause/workflow.md; stale check clean |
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
- **Requirement ID**: `REQ-001`, `REQ-007` (citation fixed; ceiling not exceeded)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `skills/python-debug-root-cause/workflow.md`
