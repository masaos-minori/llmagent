## Goal
- A change reaches `master` only through a pull request whose required checks passed, and a cycle with an unknown CI result is not reported as finished.

## Priority
High

## Scope
- **In-Scope**: Push route of the commit skill, `AGENTS.md` push exception, recording of the `gh` hang.
- **Out-of-Scope**: CI job contents, repository branch protection settings.
- **Dependencies**: N/A: none

## Background
Pushes reported `Bypassed rule violations` for 2 required checks. `.github/workflows/ci.yml` runs on `push` and `pull_request` for `master` only.

## Problem
Cycles are reported as finished while the CI state of the pushed commit is unknown.

## Reason for Change
Security fixes reached `master` this way.

## Implementation Intent
Push a work branch, open a pull request, wait for the checks, merge only on success.

## Requirements
- `REQ-001`: The push phase sends commits to a work branch and opens a pull request instead of pushing to `master`.
- `REQ-002`: The pull request is merged only after every check succeeded; a failed or unknown result is reported as not finished.
- `REQ-003`: The skill states the `gh` prerequisite: a token readable without a desktop keyring, checked with a bounded-time command before the push.
- `REQ-004`: `AGENTS.md` Execution policy covers creating and merging the session's own pull request.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
Amended 2026-12-26 (fallout): added tools/check_skill_size_baseline.txt — Shortening Phase 8 by more than 687 B brings the file under the 20480 B limit, and a row left behind fails the size check.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow-edge.md` | Modify: add the section `Phase 8: pull request route` with the commands, the time limit, and the stop conditions; change step 4 of the parallel worktree section. | Holds the new text because `workflow.md` has no size headroom. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `### Parallel session worktree` step 4 pushes `HEAD:master`; headroom 16773 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify: replace the body of `## Phase 8: Push` with a shorter pointer to the new section. | Phase 8 runs a bare `git push`. | REQ-001, REQ-002 / AC-1, AC-2 | `## Phase 8: Push`; ceiling 21167 B with headroom 0 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/SKILL.md` | Modify: restate Phase 8 and the push core rule for the pull request route. | The overview and Core rules describe a direct push. | REQ-001, REQ-002 / AC-1, AC-2 | Phase overview row 8 and `## Core rules` (checked in Step 3) | N/A: documentation or data | Verified |
| `AGENTS.md` | Modify: extend the push exception of Execution policy. | The exception covers pushing only. | REQ-004 / AC-4 | `### Execution policy`, paragraph starting `Exception to the push confirmation` (checked in Step 3) | N/A: documentation or data | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: remove the row of skills/git-commit-and-sync/workflow.md, or lower it when the file stays above the limit. | Shortening Phase 8 by more than 687 B brings the file under the 20480 B limit, and a row left behind fails the size check. | REQ-001 / AC-1 | `tools/check_skill_size.py` fails a baseline entry whose file is at or under the limit (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.github/workflows/ci.yml` | Confirms the checks run on a pull request. | REQ-002 |
| `rules/ai-execution.md` | Instruction precedence for push approval. | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The skill contains no direct push to `master`.
- `AC-2` (`REQ-002`): The merge command appears only after a successful `gh pr checks` result.
- `AC-3` (`REQ-003`): The prerequisite check is bounded in time and its failure stops the cycle.
- `AC-4` (`REQ-004`): `AGENTS.md` names pull request creation and merge.

## Tests
Documentation only. One trial change follows the route (REQ-001, REQ-002).

## Documentation Impact
N/A: skill and rule files only; no `docs/*.md`.

## Assumptions
- Owner decision: the pull request route (the recommended option reported to the owner, who then asked for Plans without objecting).
- `gh pr merge --rebase` after `gh pr checks --watch` needs no auto-merge repository setting.
- The hang is a keyring read: with `GH_TOKEN` set, `gh api` answered in 4 s; without it `gh auth status` was terminated after 25 s; `DBUS_SESSION_BUS_ADDRESS` is unset and `hosts.yml` holds no token.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.
- The repository allows rebase merging of pull requests (Needs confirmation; no authenticated query from this host). The route stops and reports if it does not.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Branch protection settings of `master`. | No authenticated query from this host. | Owner reads the settings; the route does not depend on them. | False |
| UNK-02 | Whether the owner provides a token to sessions. | Owner action. | `GH_TOKEN` in the environment, or `gh auth login --insecure-storage` (stores the token in a plain file). | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | 3 | High | not applicable |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low | 10 | High | not applicable |
| `skills/git-commit-and-sync/SKILL.md` | Modify | Low | 1 | High | not applicable |
| `AGENTS.md` | Modify | Medium | 6 | High | not applicable |
| `tools/check_skill_size_baseline.txt` | Modify | Low | N/A | N/A | not applicable |

## Design
Task path: B. The route lives in the edge file and `workflow.md` only points to it. A session on `master` pushes `HEAD` to `refs/heads/work/{id}`; it never switches the shared tree. Consumer scan: not affected: no code symbol changes. Skill size: recorded in the target rows.

## Implementation steps
1. **Phase 1**
   - [ ] Add the pull request route section in `skills/git-commit-and-sync/workflow-edge.md` (REQ-001, REQ-002, REQ-003).
2. **Phase 2**
   - [ ] Replace Phase 8 text in `skills/git-commit-and-sync/workflow.md` (REQ-001, REQ-002).
   - [ ] Remove the row of `skills/git-commit-and-sync/workflow.md`, or lower it when the file stays above the limit. (REQ-001; `tools/check_skill_size_baseline.txt`) — amendment 2026-12-26
3. **Phase 3**
   - [ ] Update the skill overview and core rules in `skills/git-commit-and-sync/SKILL.md` (REQ-001, REQ-002).
4. **Phase 4**
   - [ ] Extend the push exception in `AGENTS.md` (REQ-004).

### Release units
**Unit**: phase8-text | **Phases**: 2 | **Reason**: shortening the workflow file without updating its baseline row fails the size check.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: A host without a token cannot finish any cycle. → **Mitigation**: The prerequisite check reports it before the push; the owner can still instruct a direct push.
- **Risk**: Merging by the agent widens its permission. → **Mitigation**: The change to `AGENTS.md` is implemented only with the owner's approval of this Plan.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the pull request route section | Completed | — | 20261226-081534 |  |
| 2 | Replace Phase 8 text | Completed | — | 20261226-081534 |  |
| 3 | Update the skill overview and core rules | Completed | — | 20261226-081534 |  |
| 4 | Extend the push exception | Completed | — | 20261226-081534 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-080215_01_skills_git-commit-and-sync_workflow-edge.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-080215_02_skills_git-commit-and-sync_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-080215_03_skills_git-commit-and-sync_SKILL.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-080215_04_AGENTS.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-080215_05_tools_check_skill_size_baseline.txt.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074449_cigate001_require-ci-before-master.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075324
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`, `skills/git-commit-and-sync/workflow.md`, `skills/git-commit-and-sync/SKILL.md`, `AGENTS.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow.md` | 2 | AC-1, AC-2 | N/A | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow.md` | 2 | AC-1, AC-2 | N/A | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/SKILL.md` | 3 | AC-1, AC-2 | N/A | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/SKILL.md` | 3 | AC-1, AC-2 | N/A | Derived from confirmed evidence |
| REQ-004 | Required Changes, Acceptance Criteria | `AGENTS.md` | 4 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-001 | Amendment 2026-12-26: Shortening Phase 8 by more than 687 B brings the file under the 20480 B limit, and a row left behind fails the size check. | tools/check_skill_size_baseline.txt | Phase 2 | AC-1 | N/A: documentation or data | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-080215 -->
