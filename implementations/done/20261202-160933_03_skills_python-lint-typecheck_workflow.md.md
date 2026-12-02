## Goal
Remove the second, wrong-file citation of the Tool availability guard in the Toolchain paragraph, which already cites `rules/skill-runtime.md` one sentence earlier (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the sentence "If a tool fails to start under `uv run`, apply `skills/DESIGN.md` Tool availability guard and record ...".
- Not in scope: the rest of the paragraph.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- The first sentence of the paragraph cites `rules/skill-runtime.md`, section "Tool availability guard", so the second can refer to it as "that guard" without a second path.
- The file has 2622 B of headroom; the edit shortens the text.

## Design decisions
- Replace the path and the repeated section name by "that guard" (one owner, one citation).

## Alternatives considered
N/A: a one-sentence fix specified by the Plan.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`

### Procedure
1. Replace `apply `skills/DESIGN.md`` / `Tool availability guard and record the check as `Needs confirmation`.` (two lines) with `apply that guard` / `and record the check as `Needs confirmation`.`.

### Method
- One `Edit` call with the exact two-line old string; keep the preceding sentence untouched.

### Details
- Re-read the paragraph after the edit: it must cite `rules/skill-runtime.md` exactly once and read as one coherent instruction.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).
- `uv run python tools/check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` (below the limit).

## Completion criteria
- No `skills/DESIGN.md` citation of the guard remains in the file and the checks pass.

## Out of Scope
- Other paragraphs of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: skills/python-lint-typecheck/workflow.md; stale check clean |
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
- **Requirement ID**: `REQ-001` (citation fixed)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `skills/python-lint-typecheck/workflow.md`
