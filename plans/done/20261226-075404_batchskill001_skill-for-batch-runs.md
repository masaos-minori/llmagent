## Goal
- The repeated review-to-implementation instruction runs as a skill that reports after each batch and stops by a stated rule.

## Priority
Medium

## Scope
- **In-Scope**: New skill, slash command, routing row, progress file.
- **Out-of-Scope**: Parallel execution; changes to the pipeline skills.
- **Dependencies**: Lands after the worktree rule, which also edits `routing.md`.
  - **Depends on**: plans/20261226-075400_sesstree001_enforce-per-session-worktree.md | phase all | edits the same file

## Background
The instruction is re-run from a memo file; progress was asked about 20 times in one session.

## Problem
No progress is reported and the instruction has no stop condition.

## Reason for Change
Batch runs are the main way work is done.

## Implementation Intent
A short skill that orders the existing skills and owns only batching, progress, and stopping.

## Requirements
- `REQ-001`: The skill defines the stages and the target list input, and cites the pipeline skills for each stage.
- `REQ-002`: It reports after each batch and records progress in one file from which a later session resumes.
- `REQ-003`: It stops after a round that files no High priority issue.
- `REQ-004`: `routing.md` and a slash command reach the skill.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
Amended 2026-12-26 (fallout): added skills/DESIGN.md — The table lists every skill.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/batch-review/SKILL.md` | Create the new skill entry file. | No skill covers the run. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `skills/` holds no batch skill (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/batch-review/workflow.md` | Create the new file with stages, report format, progress file, and stop rule. | The procedure lives here. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | Same layout as other skills (checked in Step 3) | N/A: documentation or data | Verified |
| `.claude/commands/batch-review.md` | Create the new command file. | Each skill has a command. | REQ-004 / AC-4 | `.claude/commands/test-audit.md` (checked in Step 3) | N/A: documentation or data | Verified |
| `routing.md` | Modify: add the task row. | Routing is the task map. | REQ-004 / AC-4 | `## Task → skill mapping` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/DESIGN.md` | Modify: add the `batch-review` row to the skill table. | The table lists every skill. | REQ-001 / AC-1 | Row `test-audit` of the skill table (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Cited stage. | REQ-001 |
| `skills/issue-creator/SKILL.md` | Cited stage. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each stage cites one existing skill.
- `AC-2` (`REQ-002`): The progress file names done and remaining items.
- `AC-3` (`REQ-003`): The stop rule is decidable from the round's issue priorities.
- `AC-4` (`REQ-004`): The command and routing row exist.

## Tests
Gates for skill size and structure; one trial round with a small target list (REQ-002, REQ-003).

## Documentation Impact
N/A: skill files and `routing.md` only.

## Assumptions
- Owner decision: stop after a round without a High priority issue (recommendation of this Plan).
- The progress file lives outside git next to the memo files.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a test or checker pins the list of skills. | Not found by `rg` in `tools/` and `tests/` for the command directory. | Run the gates after adding the files. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/batch-review/SKILL.md` | Create | Low | N/A | N/A | not applicable |
| `skills/batch-review/workflow.md` | Create | Low | N/A | N/A | not applicable |
| `.claude/commands/batch-review.md` | Create | Low | N/A | N/A | not applicable |
| `routing.md` | Modify | Medium | 12 | High | not applicable |
| `skills/DESIGN.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Task path: B (new module). The skill restates no step of the pipeline skills. The claim rule of the worktree Plan applies to the whole run.

## Implementation steps
1. **Phase 1**
   - [ ] Create the entry file in `skills/batch-review/SKILL.md` (REQ-001, REQ-002, REQ-003).
2. **Phase 2**
   - [ ] Create the workflow in `skills/batch-review/workflow.md` (REQ-001, REQ-002, REQ-003).
3. **Phase 3**
   - [ ] Create the command in `.claude/commands/batch-review.md` (REQ-004).
4. **Phase 4**
   - [ ] Add the routing row in `routing.md` (REQ-004).
   - [ ] Modify: add the `batch-review` row to the skill table. (REQ-001; `skills/DESIGN.md`) — amendment 2026-12-26

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: The stop rule ends a run that would still find Medium defects. → **Mitigation**: The report lists the round's counts; the owner can start another round.
- **Risk**: The skill drifts from the pipeline skills. → **Mitigation**: It cites them and restates nothing.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the entry file | Completed | — | 20261226-124538 |  |
| 2 | Create the workflow | Completed | — | 20261226-124538 |  |
| 3 | Create the command | Completed | — | 20261226-124538 |  |
| 4 | Add the routing row | Completed | — | 20261226-124538 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-123716_01_skills_batch-review_SKILL.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123716_02_skills_batch-review_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-123716_03_.claude_commands_batch-review.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-123716_04_routing.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-123716_05_skills_DESIGN.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074453_batchskill001_skill-for-batch-runs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075404
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `skills/batch-review/SKILL.md`, `skills/batch-review/workflow.md`, `.claude/commands/batch-review.md`, `routing.md`, `skills/DESIGN.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `skills/batch-review/SKILL.md` | 1 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-002 | Required Changes, Acceptance Criteria | `skills/batch-review/SKILL.md` | 1 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/batch-review/SKILL.md` | 1 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `skills/batch-review/workflow.md` | 2 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-002 | Required Changes, Acceptance Criteria | `skills/batch-review/workflow.md` | 2 | AC-1, AC-2, AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/batch-review/workflow.md` | 2 | AC-1, AC-2, AC-3 | N/A | Derived from confirmed evidence |
| REQ-004 | Required Changes, Acceptance Criteria | `.claude/commands/batch-review.md` | 3 | AC-4 | N/A | Explicit in issue |
| REQ-004 | Required Changes, Acceptance Criteria | `routing.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-001 | Amendment 2026-12-26: The table lists every skill. | skills/DESIGN.md | Phase 4 | AC-1 | N/A: documentation or data | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-123716 -->
