## Goal
- Changes to security checks and persisted data are verified by a second agent, and a skipped verification is visible.

## Priority
Medium

## Scope
- **In-Scope**: Risk classes, Plan field, final report line.
- **Out-of-Scope**: Independent verification of every change; a new checker.
- **Dependencies**: Lands after the other Plans that edit `rules/workflow-lifecycle.md` and `templates/plan.md`.
  - **Depends on**: plans/20261226-075402_planclose001_close-status-and-deploy.md | phase all | edits the same file

## Background
The implementing agent also verified; one round wrote code before the Plan.

## Problem
Verification strength depends on the run, not on the risk.

## Reason for Change
Recent batches changed security checks.

## Implementation Intent
A Plan states its class; code implementation acts on it and reports the outcome.

## Requirements
- `REQ-001`: A rule defines the class `independent`: a change to a security check or to persisted data.
- `REQ-002`: The Plan records `**Verification class**` with its reason.
- `REQ-003`: Code implementation uses a separate agent for `independent` and states in the final report whether it ran.
- `REQ-004`: No code is written before the Plan exists.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify: add the section `Independent verification`. | No rule defines the class. | REQ-001, REQ-004 / AC-1, AC-4 | Headroom 9791 B (checked in Step 3) | N/A: documentation or data | Verified |
| `templates/plan.md` | Modify: document the `**Verification class**` line in the guidance. | The Plan must record it. | REQ-002 / AC-2 | Guidance section; headroom 2115 B shared with two earlier Plans (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify: add the verifier procedure and the report line. | The main workflow has 19 B headroom. | REQ-003 / AC-3 | Headroom 2156 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/code-implementation/workflow.md` | Modify: replace words in `## Final Report` with an equally long pointer. | The compact report must show the outcome. | REQ-003 / AC-3 | `## Final Report`; ceiling 40657 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/code-implementation/workflow-direct.md` | Modify: add the pointer to the direct route. | Direct Plans do not read the procedure workflow. | REQ-003 / AC-3 | Gate map; headroom 15653 B (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/issue-to-plan/workflow.md` | Step 5 already orders Plan before code. | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The class is decidable from the Plan's target rows and requirements.
- `AC-2` (`REQ-002`): The template names the line.
- `AC-3` (`REQ-003`): The final report states run or skipped.
- `AC-4` (`REQ-004`): The rule states the order.

## Tests
Gates for skill size; one trial Plan of the class (REQ-003).

## Documentation Impact
N/A: rule, skill, and template files only.

## Assumptions
- Owner decision: the classes are security checks and persisted data (recommended option).
- A missing line means `standard`.
- Verification finding: `code-implementation` reads only named sections of `rules/workflow-lifecycle.md`, so its edge section restates what the executor needs and the lifecycle header lists the new section.
- REQ-004 applies to a cycle of the issue-to-plan pipeline; a fix requested without a Plan is unaffected.
- When no separate agent can be started, the final report states the check as skipped with the reason.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the size headroom of the template suffices after the earlier Plans. | They are not implemented yet. | Measure at implementation; move text to an edge file if it does not fit. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify | Low | 5 | High | not applicable |
| `templates/plan.md` | Modify | Medium | 15 | High | not applicable |
| `skills/code-implementation/workflow-edge.md` | Modify | Low | 10 | High | not applicable |
| `skills/code-implementation/workflow.md` | Modify | Low | 30 | High | not applicable |
| `skills/code-implementation/workflow-direct.md` | Modify | Low | 2 | High | not applicable |

## Design
Task path: B (5 files). No checker is added: a missed class is visible in review and the report line. Skill size is recorded per row.

## Implementation steps
1. **Phase 1**
   - [ ] Add the rule in `rules/workflow-lifecycle.md` (REQ-001, REQ-004).
2. **Phase 2**
   - [ ] Document the Plan line in `templates/plan.md` (REQ-002).
3. **Phase 3**
   - [ ] Add the verifier procedure in `skills/code-implementation/workflow-edge.md` (REQ-003).
4. **Phase 4**
   - [ ] Add the report pointer in `skills/code-implementation/workflow.md` (REQ-003).
5. **Phase 5**
   - [ ] Add the direct route pointer in `skills/code-implementation/workflow-direct.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: A separate agent adds cost. → **Mitigation**: Limited to two classes.
- **Risk**: Headroom is too small. → **Mitigation**: A size gate failure stops the step and the Plan is amended with the edge file.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the rule | Completed | — | 20261226-124605 |  |
| 2 | Document the Plan line | Completed | — | 20261226-124605 |  |
| 3 | Add the verifier procedure | Completed | — | 20261226-124605 |  |
| 4 | Add the report pointer | Completed | — | 20261226-124605 |  |
| 5 | Add the direct route pointer | Completed | — | 20261226-124605 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-123721_01_rules_workflow-lifecycle.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123721_02_templates_plan.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-123721_03_skills_code-implementation_workflow-edge.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-123721_04_skills_code-implementation_workflow.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-123721_05_skills_code-implementation_workflow-direct.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074454_verifyind001_independent-check-by-risk.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075405
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `rules/workflow-lifecycle.md`, `templates/plan.md`, `skills/code-implementation/workflow-edge.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-direct.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-4 | N/A | Explicit in issue |
| REQ-004 | Required Changes, Acceptance Criteria | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-4 | N/A | Explicit in issue |
| REQ-002 | Required Changes, Acceptance Criteria | `templates/plan.md` | 2 | AC-2 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/code-implementation/workflow-edge.md` | 3 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/code-implementation/workflow.md` | 4 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/code-implementation/workflow-direct.md` | 5 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-123721 -->
