## Goal
- Every cycle that writes files starts in its own worktree, and a second session can see that a work item is taken.

## Priority
High

## Scope
- **In-Scope**: Cycle-start rule, claim by branch name, claim release.
- **Out-of-Scope**: A coordination service; destructive worktree cleanup.
- **Dependencies**: Lands after the pull request route, which changes the same section.
  - **Depends on**: plans/20261226-075324_cigate001_require-ci-before-master.md | phase all | edits the same file

## Background
`### Parallel session worktree` exists in `skills/git-commit-and-sync/workflow-edge.md` and is referenced only from the commit skill.

## Problem
The route is reached at commit time, after files were already changed in the shared tree.

## Reason for Change
Sessions reset, mixed, and duplicated each other's work after the route was documented.

## Implementation Intent
Move the trigger to cycle start and use the branch name `work/{id}` as the claim.

## Requirements
- `REQ-001`: A cycle that writes files creates its worktree before the first write.
- `REQ-002`: The claim is `git worktree add -b work/{id}`; its failure because the branch exists stops the cycle.
- `REQ-003`: The owner of a claim releases it after the merge with `git branch -d`; another session's claim is reported, not removed.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify: add the section `Session worktree and claim`. | No rule covers cycle start. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | Headroom 9791 B; no worktree section (checked in Step 3) | N/A: documentation or data | Verified |
| `routing.md` | Modify: add one line under `Always load alongside the skill` that points to the section. | Skills such as code implementation have 19 B headroom and cannot carry the pointer. | REQ-001 / AC-1 | `## Always load alongside the skill` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify: reword the trigger of the worktree section and allow deleting the session's own merged claim branch. | The trigger is uncommitted changes of another session. | REQ-001, REQ-003 / AC-1, AC-3 | `### Parallel session worktree` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/SKILL.md` | Modify: except the session's own merged claim branch from the branch deletion ban. | The skill forbids every branch deletion. | REQ-003 / AC-3 | `## When not to use`: `branch deletion or untracked file cleanup` (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Commit and sync phases that run inside the worktree. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `routing.md` points every writing cycle to the rule.
- `AC-2` (`REQ-002`): A second `git worktree add -b work/{id}` fails while the first claim exists.
- `AC-3` (`REQ-003`): The release step deletes only the session's own merged branch.

## Tests
Manual: claim one id twice in a scratch clone (REQ-002).

## Documentation Impact
N/A: rule and skill files only.

## Assumptions
- All parallel sessions share one clone on one host, so a local branch is visible to each.
- Ignored files such as memo files are read by absolute path, as the current section states.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the late trigger is the only reason the route was not followed. | No session records the reason. | Review the next parallel runs. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify | Low | 5 | High | not applicable |
| `routing.md` | Modify | Medium | 12 | High | not applicable |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | 3 | High | not applicable |
| `skills/git-commit-and-sync/SKILL.md` | Modify | Low | 1 | High | not applicable |

## Design
Task path: B (4 files). A branch name needs no tool and is atomic on one clone. `.claude` commands are unchanged.

## Implementation steps
1. **Phase 1**
   - [ ] Add the rule in `rules/workflow-lifecycle.md` (REQ-001, REQ-002, REQ-003).
2. **Phase 2**
   - [ ] Add the pointer in `routing.md` (REQ-001).
3. **Phase 3**
   - [ ] Reword the worktree section in `skills/git-commit-and-sync/workflow-edge.md` (REQ-001, REQ-003).
4. **Phase 4**
   - [ ] Update the deletion ban for the claim branch in `skills/git-commit-and-sync/SKILL.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: A crashed session leaves a claim. → **Mitigation**: The rule reports the branch, its worktree, and its last commit for the owner to release.
- **Risk**: The exception widens into general branch deletion. → **Mitigation**: It names only the merged `work/{id}` branch and uses `git branch -d`.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the rule | Completed | — | 20261226-094925 |  |
| 2 | Add the pointer | Completed | — | 20261226-094925 |  |
| 3 | Reword the worktree section | Completed | — | 20261226-094925 |  |
| 4 | Except the claim branch from the deletion ban | Completed | — | 20261226-094925 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-085708_01_rules_workflow-lifecycle.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-085708_02_routing.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-085708_03_skills_git-commit-and-sync_workflow-edge.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-085708_04_skills_git-commit-and-sync_SKILL.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074450_sesstree001_enforce-per-session-worktree.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075400
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `rules/workflow-lifecycle.md`, `routing.md`, `skills/git-commit-and-sync/workflow-edge.md`, `skills/git-commit-and-sync/SKILL.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-002 | Required Changes, Acceptance Criteria | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Required Changes, Acceptance Criteria | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `routing.md` | 2 | AC-1 | N/A | Explicit in issue |
| REQ-001 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 3 | AC-1, AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 3 | AC-1, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/SKILL.md` | 4 | AC-3 | N/A | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-085708 -->
