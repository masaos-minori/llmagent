## Goal
State in the title and intro of `rules/workflow-lifecycle.md` that `code-implementation` also uses three of its sections (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the title line and the first sentence under it.
- Not in scope: any rule text below.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- The Target Validation section already says it applies to `code-implementation`; the Correction-and-Recheck Cycle Bound names `code-implementation` Step 3b; Plan Amendment Approval Classes is cited by the code-implementation workflow.
- The file has 9167 B of headroom; the edit adds well under 200 B.

## Design decisions
- Add one sentence naming the three sections that `code-implementation` uses, and extend the title to say so, so a reader of either place gets the same scope.

## Alternatives considered
N/A: a two-line wording change specified by the Plan.

## Implementation
### Target file
`rules/workflow-lifecycle.md`

### Procedure
1. Change the title to `# Workflow Lifecycle Rules (Shared: issue-to-plan, plan-to-impl-procedure; in part code-implementation)`.
2. After the sentence `Applies to document-generation workflows: issue-to-plan, plan-to-impl-procedure.` add: `code-implementation also uses Target Validation, Plan Amendment Approval Classes, and the Correction-and-Recheck Cycle Bound.`.

### Method
- Two `Edit` calls on the exact old strings.

### Details
- The wording must stay consistent with the Step 7 sentence written in the code-implementation document of this Plan (three sections, Archival Move and Plan Freeze not applying to it).

## Compatibility considerations
N/A: wording only; no rule text changes.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` (no finding).
- `uv run python tools/check_skills_heading_cycles.py` (no cycle).
- `uv run python tools/check_skill_size.py --headroom rules/workflow-lifecycle.md` (below the limit).

## Completion criteria
- Title and intro name `code-implementation` and its three sections, and the checks pass.

## Out of Scope
- Any rule text of the file; moving sections out of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: `rules/workflow-lifecycle.md`; stale check clean |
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
- **Related target files**: `rules/workflow-lifecycle.md`
