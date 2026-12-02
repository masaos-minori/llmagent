## Goal
Rewrite `prompts/02_plan-to-implementation-procedure.md` as the role line plus a pointer to the plan-to-implementation skill and workflow (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the whole file.
- Not in scope: `skills/plan-to-implementation-procedure/`.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 27 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Order: the skill-citation Plan (pipeaudit001) retargets this prompt's scope pointer first (its procedure for this file, seq 04 to 06 of that Plan, must be implemented before this document), and this document then rewrites the whole file, so the retargeted pointer disappears with the rest of the restated blocks.
- No prompt-only rule exists in this file: its Tasks block is "Follow `workflow.md` Step N in full" for Steps 0 to 4, and its extra sentences (the Plan's `Source issue` reuse, the move needs no approval) are in workflow Steps 2 and 4 (checked in Step 2 of the Plan).
- Prompt-only rules: none remain after the dispositions below; the workflow owns every step rule, and `rules/ai-execution.md` Instruction Precedence ranks a prompt above a workflow, so a restated rule would override the workflow's own.

## Design decisions
- Keep the role line and add the same shape of pointer paragraph as the issue-to-plan prompt.

## Alternatives considered
N/A: the shape is fixed by the Plan.

## Implementation
### Target file
`prompts/02_plan-to-implementation-procedure.md`

### Procedure
1. Replace the file content with the role line `You are a senior software architect and implementation writer.` followed by one paragraph: `Convert each target Plan into file-level implementation procedure documents by following `skills/plan-to-implementation-procedure/SKILL.md` and `skills/plan-to-implementation-procedure/workflow.md`, Steps 0 to 4 in order, one Plan at a time. The workflow owns the pipeline position, the allowed file operations, and every step rule.`

### Method
- Write the file with the final content in one `Write` (read it first); the result is under 1 KB.

### Details
- Record the before and after bytes (2859 B before) in the change description.
- After the rewrite no Workflow position, Allowed file operations, Shared Rules, Repository Tool Usage, Out of scope, or Tasks block remains.

## Compatibility considerations
Entry behavior is unchanged; the file name is unchanged.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py`.
- `uv run python tools/check_skill_size.py --headroom prompts/02_plan-to-implementation-procedure.md` (the file shrinks).
- Read-through: the prompt names the skill, the workflow, and Steps 0 to 4 and restates no step rule.

## Completion criteria
- The prompt is the role line and the pointer, and the checks pass.

## Out of Scope
- The other prompts and the skills.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `prompts/02_plan-to-implementation-procedure.md`; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-165447 | 20261202-165447 | shared end-of-run full suite 17419 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-003` (prompt reduced to role line and pointer)
- **Source issue**: issues/20261202-153149_pipeaudit005_prompts-entry-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-160110_pipeaudit005_prompts-entry-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161849
- **Related target files**: `prompts/02_plan-to-implementation-procedure.md`
