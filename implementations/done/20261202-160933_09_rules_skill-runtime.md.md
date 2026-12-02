## Goal
Replace the two-skill user list in the intro of `rules/skill-runtime.md` with a neutral statement of what the file holds (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two intro lines that begin `Runtime sections that the pipeline skills load at Step 0`.
- Not in scope: the sections.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Skills other than the two named (`issue-creator`, `python-design`, `python-code-review`, `python-debug-root-cause`, `python-lint-typecheck`) cite its sections, so a user list goes stale.
- The file has 16505 B of headroom.

## Design decisions
- Describe the content (the five sections by name) instead of the users, so the intro stays true when users change.

## Alternatives considered
N/A: a two-line wording change specified by the Plan.

## Implementation
### Target file
`rules/skill-runtime.md`

### Procedure
1. Replace the two lines `Runtime sections that the pipeline skills load at Step 0 (`issue-to-plan`,` / `` `plan-to-implementation-procedure`). `` with `Shared runtime sections that skills cite: output language, the analysis-only phase constraint, the change-impact table, the tool availability guard, and out-of-scope paths.`.

### Method
- One `Edit` call with the exact two-line old string.

### Details
- The five names must match the file's headings (`### Output language`, `### Analysis-only phase constraint`, `### Change-impact table`, `### Tool availability guard`, `### Out-of-scope paths`).

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).
- `uv run python tools/check_skill_size.py --headroom rules/skill-runtime.md` (below the limit).

## Completion criteria
- The intro names no skill and lists the five sections, and the checks pass.

## Out of Scope
- The sections themselves.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: `rules/skill-runtime.md`; stale check clean |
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
- **Requirement ID**: `REQ-003` (scope statement consistent)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `rules/skill-runtime.md`
