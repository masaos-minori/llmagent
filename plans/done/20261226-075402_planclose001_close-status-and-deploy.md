## Goal
- A Plan whose procedures are all archived holds no unfinished row, and undeployed commits can be listed with security fixes marked.

## Priority
High

## Scope
- **In-Scope**: Archived-status check for Plans, baseline, removal of the deploy step from Plans, pending-deploy list.
- **Out-of-Scope**: Automatic deployment; rewriting archived Plans.
- **Dependencies**: Lands after the two Plans that edit the same files.
  - **Depends on**: plans/20261226-075401_artsize001_widen-direct-route.md | phase all | edits the same file

## Background
An archived Plan's `Pending` rows are by design until its procedures are implemented (`skills/code-implementation/workflow.md` Plan Execution Status update). Of 75 Plans of 2026-12-23 to 2026-12-26 with unfinished rows, 66 have every listed procedure archived, 3 have open ones, and 6 are otherwise.

## Problem
The 66 are recording gaps that no gate detects, and nothing lists what is not deployed.

## Reason for Change
Security fixes waited for deployment without a list.

## Implementation Intent
Detect the gap when it can be decided, and derive the pending list from `/opt/llm/DEPLOYED_REV`.

## Requirements
- `REQ-001`: `--archived-status` reports a `plans/done/` Plan whose listed procedures are all archived but which has an unfinished step or work item row.
- `REQ-002`: The currently affected archived Plans are listed in the baseline and are not edited.
- `REQ-003`: Plans carry no deploy step.
- `REQ-004`: A tool lists commits since the deployed revision that change `scripts/`, `config/`, or `deploy/`, and marks those with a `Security-Fix:` trailer; a missing revision file is reported as unknown.
- `REQ-005`: The commit and deploy skills state the trailer and the listing command.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
Amended 2026-12-26 (fallout): added tools/check_workitem_structure.py — The docstring says only procedures are judged for unfinished rows.
Amended 2026-12-26 (fallout): added rules/tool-gates.md — The row describes the checker without the Plan rule.
Amended 2026-12-26 (fallout): added skills/code-implementation/workflow-edge.md — The path says to leave check-only rows, which the new gate reports.
Amended 2026-12-26 (fallout): added skills/git-commit-and-sync/workflow.md — The edge file is loaded only when the workflow names a section.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_archived_check.py` | Modify: add the Plan unfinished-row scan. | The scan covers `implementations/done/` only for rows. | REQ-001 / AC-1 | `find_archived_status_findings`: `directory = ... "implementations" / "done"` (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tests/tools/test_check_workitem_structure.py` | Modify: add cases for all-archived, one-open, and baselined Plans. | New branches need tests. | REQ-001, REQ-002 / AC-1, AC-2 | Existing checker tests (checked in Step 3) | itself | Verified |
| `tools/check_archived_status_baseline.txt` | Modify: add the affected Plan paths. | A full run would fail on them. | REQ-002 / AC-2 | Loaded by `load_archived_status_baseline` (checked in Step 3) | N/A: documentation or data | Verified |
| `tools/list_pending_deploy.py` | Create the new tool that lists undeployed commits. | Nothing lists them. | REQ-004 / AC-4 | `deploy/deploy.sh` records `/opt/llm/DEPLOYED_REV` with `manage_binaries.py record-revision` (checked in Step 3) | `tests/tools/test_list_pending_deploy.py` | Verified |
| `tests/tools/test_list_pending_deploy.py` | Create the new test file. | The tool needs tests. | REQ-004 / AC-4 | No existing test (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the tool row. | `check_tool_descriptions_sync.py` requires it. | REQ-004 / AC-4 | Tool inventory rule (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: replace the deploy step bullet of Step 5 and the Step 8 cross-check wording. | They require a deploy step. | REQ-003 / AC-3 | Bullet `A deploy step MUST be included`; headroom 865 B (checked in Step 3) | N/A: documentation or data | Verified |
| `templates/plan.md` | Modify: replace the Phase 3 deploy placeholder and the note that no gate detects unfinished rows. | The skeleton mandates deploy checks. | REQ-003 / AC-3 | `Phase 3: Deployment & Verification`; `detected by no gate` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/deploy/workflow.md` | Modify: run the listing command in Phase 1. | The operator needs the list before deploying. | REQ-004, REQ-005 / AC-4, AC-5 | `## Phase 1: Pre-deploy check`; headroom 7128 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify: add the `Security-Fix:` trailer rule. | The marking needs a source. | REQ-005 / AC-5 | Headroom 16773 B (checked in Step 3) | N/A: documentation or data | Verified |
| `tools/check_workitem_structure.py` | Modify: state the Plan rule in the `--archived-status` paragraph of the module docstring. | The docstring says only procedures are judged for unfinished rows. | REQ-001 / AC-1 | Docstring paragraph `--archived-status [--baseline PATH]` (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `rules/tool-gates.md` | Modify: add the Plan rule to the archived-status row. | The row describes the checker without the Plan rule. | REQ-001 / AC-1 | Row `A procedure was added to or changed under` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/code-implementation/workflow-edge.md` | Modify: state in the manual status path that no Plan row stays unfinished once every procedure is archived. | The path says to leave check-only rows, which the new gate reports. | REQ-001 / AC-1 | Section `Plan Execution Status update: manual path` (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify: name the trailer section of the edge file from Step 5c. | The edge file is loaded only when the workflow names a section. | REQ-005 / AC-5 | `### Step 5c: Write the message`; headroom 388 B (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/close_procedures_batch.py` | How steps and work items are completed. | REQ-001 |
| `tools/_validation_gate_defs.py` | Gate `check_archived_status` trigger paths; a miss for `plans/done/` is an additional target. | REQ-001 |
| `deploy/deploy.sh` | Format and place of the revision record. | REQ-004 |
| `skills/code-implementation/workflow.md` | States that archived `Pending` steps are normal before implementation. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A fixture Plan with all procedures archived and a `Pending` row is reported; one open procedure suppresses it.
- `AC-2` (`REQ-002`): `uv run python tools/check_workitem_structure.py --archived-status` passes on the repository.
- `AC-3` (`REQ-003`): The template and Step 5 require no deploy step.
- `AC-4` (`REQ-004`): The tool lists a marked commit first and reports unknown without the revision file.
- `AC-5` (`REQ-005`): Both skills name the trailer or the command.

## Tests
Unit tests for the scan and for the new tool with a temporary repository (REQ-001, REQ-002, REQ-004).

## Documentation Impact
N/A: tools, skills, and template only.

## Assumptions
- The issue asked that no Plan be archived with an unfinished row; corrected, because Plans are archived before implementation. The rule applies once all procedures are archived.
- Corrected by verification: `close_procedures_batch.py --complete-rows` completes rows of procedures only, and `--plan-steps` refuses a step that cites no target file. A carried-out check-only step is completed with `manage_workitem_stage.py set-step-status plan`; a step that will not be carried out is set to `N/A`. The finding message states this.
- The Plan scan is skipped when a caller passes `done_dir` (test fixtures), as the value scan already follows it; otherwise existing tests would read the real archive.
- With `--file`, a Plan is judged when its own path or one of its listed procedures is named, so archiving the last procedure reports the Plan.
- A Plan that lists no procedure, or lists one that exists in neither directory, is not judged.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None open: `record_revision` in `tools/manage_binaries.py` writes JSON with `commit`, `dirty`, `deployed_at`, and `binaries`. | N/A: resolved by verification | The tool reads `commit`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_archived_check.py` | Modify | Medium | 2 | High | not applicable |
| `tests/tools/test_check_workitem_structure.py` | Modify | Low | 11 | High | not applicable |
| `tools/check_archived_status_baseline.txt` | Modify | Low | N/A | N/A | not applicable |
| `tools/list_pending_deploy.py` | Create | Low | N/A | N/A | not applicable |
| `tests/tools/test_list_pending_deploy.py` | Create | Low | N/A | N/A | not applicable |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 147 | High | not applicable |
| `skills/issue-to-plan/workflow.md` | Modify | Low | 31 | High | not applicable |
| `templates/plan.md` | Modify | Medium | 15 | High | not applicable |
| `skills/deploy/workflow.md` | Modify | Low | 1 | High | not applicable |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | 3 | High | not applicable |
| `tools/check_workitem_structure.py` | Modify | Low | N/A | N/A | not applicable |
| `rules/tool-gates.md` | Modify | Low | N/A | N/A | not applicable |
| `skills/code-implementation/workflow-edge.md` | Modify | Low | N/A | N/A | not applicable |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low | N/A | N/A | not applicable |

## Design
Task path: B. Row completeness is judged from files, not from memory: a work item of type Procedure is done when its basename is in `implementations/done/`. The pending list is derived from git, so it cannot drift from what was pushed. Historical commits carry no trailer and are listed unmarked. Module size: the checker module is 4897 B.

## Implementation steps
1. **Phase 1**
   - [ ] Add the Plan scan in `tools/_workitem_archived_check.py` (REQ-001).
   - [ ] Modify: state the Plan rule in the `--archived-status` paragraph of the module docstring. (REQ-001; `tools/check_workitem_structure.py`) — amendment 2026-12-26
   - [ ] Modify: add the Plan rule to the archived-status row. (REQ-001; `rules/tool-gates.md`) — amendment 2026-12-26
2. **Phase 2**
   - [ ] Add its tests in `tests/tools/test_check_workitem_structure.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [ ] Add the baseline rows in `tools/check_archived_status_baseline.txt` (REQ-002).
4. **Phase 4**
   - [ ] Create the listing tool in `tools/list_pending_deploy.py` (REQ-004).
5. **Phase 5**
   - [ ] Create its tests in `tests/tools/test_list_pending_deploy.py` (REQ-004).
6. **Phase 6**
   - [ ] Register the tool in `tools/TOOL_DESCRIPTIONS.md` (REQ-004).
7. **Phase 7**
   - [ ] Remove the deploy step rule in `skills/issue-to-plan/workflow.md` (REQ-003).
   - [ ] Modify: state in the manual status path that no Plan row stays unfinished once every procedure is archived. (REQ-001; `skills/code-implementation/workflow-edge.md`) — amendment 2026-12-26
8. **Phase 8**
   - [ ] Update the skeleton in `templates/plan.md` (REQ-003).
9. **Phase 9**
   - [ ] Add the listing step in `skills/deploy/workflow.md` (REQ-004, REQ-005).
10. **Phase 10**
   - [ ] Add the trailer rule in `skills/git-commit-and-sync/workflow-edge.md` (REQ-005).
   - [ ] Modify: name the trailer section of the edge file from Step 5c. (REQ-005; `skills/git-commit-and-sync/workflow.md`) — amendment 2026-12-26

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |
| Checker code | Unit | `uv run pytest tests/tools/test_check_workitem_structure.py tests/tools/test_list_pending_deploy.py -q` | No failure | Existing modules: 267 passed with the gate runner tests |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: Baseline rows need the owner's approval. → **Mitigation**: Approval of this Plan covers the listed rows.
- **Risk**: The gate fails in the middle of a batch. → **Mitigation**: It applies only after the last procedure is archived, when the rows are due.
- **Risk**: Removing the deploy step loses hand-off notes. → **Mitigation**: The pending list replaces them; deployment stays a user decision.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Plan scan | Completed | — | 20261226-124427 |  |
| 2 | Add its tests | Completed | — | 20261226-124427 |  |
| 3 | Add the baseline rows | Completed | — | 20261226-124427 |  |
| 4 | Create the listing tool | Completed | — | 20261226-124427 |  |
| 5 | Create its tests | Completed | — | 20261226-124427 |  |
| 6 | Register the tool | Completed | — | 20261226-124427 |  |
| 7 | Remove the deploy step rule | Completed | — | 20261226-124427 |  |
| 8 | Update the skeleton | Completed | — | 20261226-124427 |  |
| 9 | Add the listing step | Completed | — | 20261226-124427 |  |
| 10 | Add the trailer rule | Completed | — | 20261226-124427 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-123710_01_tools__workitem_archived_check.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123710_02_tests_tools_test_check_workitem_structure.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-123710_03_tools_check_archived_status_baseline.txt.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-123710_04_tools_list_pending_deploy.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-123710_06_tools_TOOL_DESCRIPTIONS.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261226-123710_07_skills_issue-to-plan_workflow.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261226-123710_08_templates_plan.md.md | 8 | Procedure | Completed | — | — |
| implementations/20261226-123710_09_skills_deploy_workflow.md.md | 9 | Procedure | Completed | — | — |
| implementations/20261226-123710_10_skills_git-commit-and-sync_workflow-edge.md.md | 10 | Procedure | Completed | — | — |
| implementations/20261226-123710_11_tools_check_workitem_structure.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123710_12_rules_tool-gates.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123710_13_skills_code-implementation_workflow-edge.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261226-123710_14_skills_git-commit-and-sync_workflow.md.md | 10 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074452_planclose001_close-status-and-deploy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075402
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `tools/_workitem_archived_check.py`, `tests/tools/test_check_workitem_structure.py`, `tools/check_archived_status_baseline.txt`, `tools/list_pending_deploy.py`, `tests/tools/test_list_pending_deploy.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/issue-to-plan/workflow.md`, `templates/plan.md`, `skills/deploy/workflow.md`, `skills/git-commit-and-sync/workflow-edge.md`, `tools/check_workitem_structure.py`, `rules/tool-gates.md`, `skills/code-implementation/workflow-edge.md`, `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `tools/_workitem_archived_check.py` | 1 | AC-1 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `tests/tools/test_check_workitem_structure.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `tests/tools/test_check_workitem_structure.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `tools/check_archived_status_baseline.txt` | 3 | AC-2 | N/A | Derived from confirmed evidence |
| REQ-004 | Required Changes, Acceptance Criteria | `tools/list_pending_deploy.py` | 4 | AC-4 | `tests/tools/test_list_pending_deploy.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Acceptance Criteria | `tests/tools/test_list_pending_deploy.py` | 5 | AC-4 | `tests/tools/test_list_pending_deploy.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes, Acceptance Criteria | `tools/TOOL_DESCRIPTIONS.md` | 6 | AC-4 | N/A | Derived from confirmed evidence |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/issue-to-plan/workflow.md` | 7 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `templates/plan.md` | 8 | AC-3 | N/A | Explicit in issue |
| REQ-004 | Required Changes, Acceptance Criteria | `skills/deploy/workflow.md` | 9 | AC-4, AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes, Acceptance Criteria | `skills/deploy/workflow.md` | 9 | AC-4, AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Required Changes, Acceptance Criteria | `skills/git-commit-and-sync/workflow-edge.md` | 10 | AC-5 | N/A | Derived from confirmed evidence |
| REQ-001 | Amendment 2026-12-26: The docstring says only procedures are judged for unfinished rows. | tools/check_workitem_structure.py | Phase 1 | AC-1 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-26: The row describes the checker without the Plan rule. | rules/tool-gates.md | Phase 1 | AC-1 | N/A: documentation or data | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-26: The path says to leave check-only rows, which the new gate reports. | skills/code-implementation/workflow-edge.md | Phase 7 | AC-1 | N/A: documentation or data | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-26: The edge file is loaded only when the workflow names a section. | skills/git-commit-and-sync/workflow.md | Phase 10 | AC-5 | N/A: documentation or data | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-123710 -->
