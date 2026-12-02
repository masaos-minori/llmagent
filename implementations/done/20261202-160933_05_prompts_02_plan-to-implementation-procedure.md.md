## Goal
Make the "Out of scope" pointer name the "Allowed file operations" heading that exists in the plan-to-implementation workflow (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the one pointer sentence (it wraps over two lines).
- Not in scope: the rest of the prompt.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- `skills/plan-to-implementation-procedure/workflow.md` has `## Allowed file operations` and no "Out of Scope" heading.
- Overlap judgment carried from the Plan: sequencing dependency — the entry-prompt rewrite Plan (pipeaudit005) edits this file afterwards.

## Design decisions
- Retarget to the existing heading; keep the two-line wrapping.

## Alternatives considered
N/A: the Plan decided the retarget.

## Implementation
### Target file
`prompts/02_plan-to-implementation-procedure.md`

### Procedure
1. Replace `Out of Scope for the full` (end of the first line) with `Allowed file operations for the full`, leaving `list.` on the next line.

### Method
- One `Edit` call; include the leading `workflow.md` words to keep the old string unique.

### Details
- The sentence reads `See `skills/plan-to-implementation-procedure/workflow.md` Out of Scope for the full` / `list.`.

## Compatibility considerations
N/A: wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).
- `uv run python tools/check_skill_size.py --headroom prompts/02_plan-to-implementation-procedure.md` (below the limit).

## Completion criteria
- The pointer names an existing heading and the checks pass.

## Out of Scope
- Rewriting or shrinking the prompt (Plan pipeaudit005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: `prompts/02_plan-to-implementation-procedure.md`; stale check clean |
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
- **Requirement ID**: `REQ-002` (scope pointer names an existing heading)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `prompts/02_plan-to-implementation-procedure.md`
