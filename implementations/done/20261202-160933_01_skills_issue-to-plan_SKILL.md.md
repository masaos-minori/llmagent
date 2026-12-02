## Goal
Make the two citations of `skills/issue-to-plan/SKILL.md` that name `skills/DESIGN.md` point at `rules/skill-runtime.md`, which owns both sections (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Purpose sentence citing the "Analysis-only phase constraint" and the Path B note citing the "Tool availability guard".
- Not in scope: any other text of the file.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Both headings exist in `rules/skill-runtime.md` (`### Analysis-only phase constraint`, `### Tool availability guard`) and in no heading of `skills/DESIGN.md` (checked in Step 2 of the Plan).
- The file has 12555 B of headroom against its size limit; each replacement adds 6 B.

## Design decisions
- Cite the owner file and keep the section names and line wrapping unchanged, so only the file path differs.

## Alternatives considered
N/A: a two-citation fix specified by the Plan.

## Implementation
### Target file
`skills/issue-to-plan/SKILL.md`

### Procedure
1. In the Purpose paragraph replace `see `skills/DESIGN.md`` (the line ends there and "Analysis-only phase constraint;" starts the next line) with `see `rules/skill-runtime.md``.
2. In the Path B note (the blockquote after the Routing criteria) replace `see `skills/DESIGN.md` Tool availability` with `see `rules/skill-runtime.md` Tool availability` (the word "guard." stays on the next quoted line).

### Method
- Use two `Edit` calls with the exact old strings; each occurs once in the file.
- This is a procedure-text revision of a skill file, so it does not route through `python-documentation` (`routing.md` Documentation row exception).

### Details
- After the edit, `rg -n "skills/DESIGN.md" skills/issue-to-plan/SKILL.md` must show no citation of either section name.
- Do not touch `skills/issue-to-plan/workflow.md`, which already cites `rules/skill-runtime.md` correctly at Step 0.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).
- `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/SKILL.md` (below the limit).

## Completion criteria
- Both citations name `rules/skill-runtime.md`, and the three checks pass.

## Out of Scope
- The `skills/DESIGN.md` citations of other sections elsewhere in the repository; the checker change (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: skills/issue-to-plan/SKILL.md; stale check clean |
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
- **Requirement ID**: `REQ-001` (no `skills/DESIGN.md` citation of runtime-rule sections)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `skills/issue-to-plan/SKILL.md`
