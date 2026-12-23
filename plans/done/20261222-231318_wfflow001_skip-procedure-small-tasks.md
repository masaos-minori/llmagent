## Goal
- A Path A plan with no open design decision can be implemented from the plan alone, with every current gate applied.

## Priority
Medium

## Scope
- **In-Scope**: Route fields and their check; a close-plan gate; a direct implementation workflow; template and routing updates.
- **Out-of-Scope**: Changing Path B; removing the procedure stage; weakening any verification step; changing `skills/code-implementation/workflow.md` or `skills/issue-to-plan/workflow.md`.
- **Dependencies**: Recommended after the plan titled Align the work-item tools with their templates (wfflow005); not required.

## Background
A 2026-12-22 review found about 203,000 added lines of work items against 23,000 of code and tests, and three Path A tasks restating one change in three documents.

## Problem
A small change pays for a third document and a third verification pass that add little.

## Reason for Change
The cost repeats on every small task.

## Implementation Intent
Add one explicit opt-in route from a frozen Path A plan to implementation, with tool-checked entry and exit conditions.

## Requirements
- `REQ-001`: The entry condition is readable from the Plan: route `direct`, task path `A`, at most 3 target rows, `Frozen`, and no `Blocking? = True` Unknown.
- `REQ-002`: A direct-route Plan holds, per target file, the change location, the method, and the validation command, in an optional `### Direct route details` section placed right after the `Implementation Target Files` table.
- `REQ-003`: A direct-route Plan is archived only when every Execution Status row is finished.
- `REQ-004`: Code implementation accepts a direct Plan, with stale detection, validation, documentation, and archiving.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_route.py` | Create the route rules: parse the route fields and check the entry condition | No tool reads a route | `REQ-001` | New file; `freeze_status` in `tools/_workitem_fields.py` shows the single-line field pattern (checked in Step 3) | N/A: covered through the structure checker tests | Verified |
| `tools/check_workitem_structure.py` | Modify to report a direct-route Plan that breaks the entry condition | The entry condition must be checked from the Plan text | `REQ-001` | `collect_single_file_findings` handles Plan findings (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tools/manage_workitem_stage.py` | Modify `cmd_close_plan` to refuse a direct-route Plan with an unfinished Execution Status row | No gate detects an unfinished row of an archived Plan | `REQ-003` | `cmd_close_plan` checks only unrecorded procedures (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tests/tools/test_check_workitem_structure.py` | Modify by adding route condition cases | New findings need tests | `REQ-001` | Existing fixture-based checker tests (checked in Step 3) | itself | Verified |
| `tests/tools/test_manage_workitem_stage.py` | Modify by adding close-plan cases | New refusal needs tests | `REQ-003` | Existing `close-plan` tests (checked in Step 3) | itself | Verified |
| `templates/plan.md` | Modify to add the route fields and the per-file method the direct route needs | The Plan must hold what the procedure holds today | `REQ-001`, `REQ-002` | `## Implementation Target Files` with `**Freeze status**` in `templates/plan.md` (checked in Step 3) | N/A: template | Verified |
| `skills/issue-to-plan/SKILL.md` | Modify by adding a pointer to the direct route section | The route is chosen at the plan stage | `REQ-004` | `## Routing (AI Task Size Assessment)`; 6667 B of 20480 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/issue-to-plan/workflow-edge.md` | Modify by adding the direct route section | `workflow.md` has 0 B of headroom | `REQ-001`, `REQ-002` | 9236 B of 20480 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/code-implementation/workflow-direct.md` | Create the direct implementation workflow with stale detection, validation, and archiving | Code implementation accepts only a procedure today | `REQ-004` | New file; `skills/code-implementation/workflow.md` equals its size ceiling 40715 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/code-implementation/SKILL.md` | Modify to accept a direct-route Plan as input | The skill must load the new workflow | `REQ-004` | `description` and Loading order name only `implementations/*.md` (checked in Step 3) | N/A: instruction text | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify to exclude direct-route Plans | A direct Plan must not get a procedure | `REQ-004` | Skill `description` accepts any approved Plan (checked in Step 3) | N/A: instruction text | Verified |
| `routing.md` | Modify the task table row for implementation | The route must be discoverable | `REQ-004` | Row `Implementation procedure -> code` in `routing.md` (checked in Step 3) | N/A: instruction text | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the rows of the two changed tools | The catalog describes tool behavior | `REQ-001`, `REQ-003` | `tools/TOOL_DESCRIPTIONS.md` rows for the changed tools (checked in Step 3) | N/A: documentation of tools | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/code-implementation/workflow.md` | Holds the gates the direct workflow must keep. | `REQ-004` |
| `skills/plan-to-implementation-procedure/workflow.md` | Holds the revalidation the procedure stage does. | `REQ-004` |
| `tools/finalize_procedures.py` | Exits 1 for a Plan without procedures; not run on the direct route. | `REQ-003` |
| `tools/check_evidence_freshness.py` | Stale detection for a Plan. | `REQ-004` |
| `tools/audit_plan_target_paths.py` | Target path existence check before implementation. | `REQ-004` |
| `tools/detect_stale_references.py` | Ran on one Frozen Plan and reported not stale. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The structure checker reports a `direct` Plan that breaks any part.
- `AC-2` (`REQ-002`): The template and the plan-stage section state these items.
- `AC-3` (`REQ-003`): `close-plan` refuses a direct Plan with an unfinished row and accepts one with none.
- `AC-4` (`REQ-004`): The direct workflow names each gate of the procedure route.

## Tests
- `REQ-001`: one test per condition and one passing case.
- `REQ-002`: `run_validation_gates.py` passes.
- `REQ-003`: tests for both cases and for a procedure-route Plan.
- `REQ-004`: `run_validation_gates.py` passes and a gate-by-gate comparison is recorded.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- The route is opt-in: a Plan without the route field uses the procedure route, so existing Plans stay valid.
- Task path `A` is the author's assertion under `SKILL.md` Routing; the tool checks the row count and the Unknowns, not interface or schema changes.
- The overlaps with wfflow002, wfflow003, wfflow004, and wfflow005 on shared files edit other sections and are compatible.
- This plan uses at most 700 B of the size headroom of `templates/plan.md`.
- The user decided on 2026-12-23 to skip the trial of two or three small tasks that an earlier draft required first (former REQ-005). The risk is mitigated by the gate-by-gate comparison in the instruction phase; the direct route is checked in practice on the first small task that uses it.
- The per-file items of `REQ-002` go in an optional `### Direct route details` section after the target table (user decision 2026-12-23): the table columns and the required `##` headings of `templates/plan.md` do not change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_route.py` | Create | Low | 0 | N/A | not applicable (rsynced) |
| `tools/check_workitem_structure.py` | Modify | Medium | 6 | High | not applicable (rsynced) |
| `tools/manage_workitem_stage.py` | Modify | High | 8 | High | not applicable (rsynced) |
| `tests/tools/test_check_workitem_structure.py` | Modify | Low | 9 | High | not applicable |
| `tests/tools/test_manage_workitem_stage.py` | Modify | Low | 4 | High | not applicable |
| `templates/plan.md` | Modify | Medium | 11 | High | not applicable |
| `skills/issue-to-plan/SKILL.md` | Modify | Low | 10 | High | not applicable |
| `skills/issue-to-plan/workflow-edge.md` | Modify | Low | 6 | High | not applicable |
| `skills/code-implementation/workflow-direct.md` | Create | Low | 0 | N/A | not applicable |
| `skills/code-implementation/SKILL.md` | Modify | Low | 8 | High | not applicable |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Low | 7 | High | not applicable |
| `routing.md` | Modify | High | 8 | High | not applicable |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High | not applicable (rsynced) |

## Design
- Route fields: `**Task path**: A` and `**Implementation route**: direct`, single lines next to `**Freeze status**`. Alternative rejected: infer the route from the missing procedure, which is not testable before implementation.
- New module `tools/_workitem_route.py` keeps both callers small (`check_workitem_structure.py` 18637 B, `manage_workitem_stage.py` 25960 B of 32768 B).
- Stale detection on the direct route: `check_evidence_freshness.py check`, `audit_plan_target_paths.py`, and `detect_stale_references.py` on the Plan; a mismatch aborts, as for a procedure.
- Archiving: `close-plan` moves the Plan after implementation. No procedure file is created.
- Instruction text goes into new or uncapped files; both capped `workflow.md` files stay unchanged.
- The checker requires `### Direct route details` only when the route is `direct`, and requires one entry per target row.
- Architecture and dependency analysis: `tools/` modules only, no import cycle expected (`_workitem_route.py` imports only field readers). Operational inspection: no service or database. Consumer scan: `close-plan` gains a refusal; its callers are the skills and `tests/tools/test_manage_workitem_stage*.py`. Tool inventory: a private `_` module needs no catalog row.

## Implementation steps
1. **Phase 1: Tool gates**
   - [ ] Create `tools/_workitem_route.py` (REQ-001).
   - [ ] Update `tools/check_workitem_structure.py` to report route findings (REQ-001).
   - [ ] Update `tools/manage_workitem_stage.py` to refuse unfinished rows of a direct Plan (REQ-003).
   - [ ] Add the route cases to `tests/tools/test_check_workitem_structure.py` (REQ-001).
   - [ ] Add the close-plan cases to `tests/tools/test_manage_workitem_stage.py` (REQ-003).
2. **Phase 2: Instructions**
   - [ ] Add the route fields and per-file items to `templates/plan.md` (REQ-001, REQ-002).
   - [ ] Add the pointer to `skills/issue-to-plan/SKILL.md` (REQ-004).
   - [ ] Add the direct route section to `skills/issue-to-plan/workflow-edge.md` (REQ-001, REQ-002).
   - [ ] Create `skills/code-implementation/workflow-direct.md` (REQ-004).
   - [ ] Update `skills/code-implementation/SKILL.md` to accept a direct Plan (REQ-004).
   - [ ] Update `skills/plan-to-implementation-procedure/SKILL.md` to exclude direct Plans (REQ-004).
   - [ ] Update the implementation row of `routing.md` (REQ-004).
   - [ ] Update the tool rows in `tools/TOOL_DESCRIPTIONS.md` (REQ-001, REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| tools | Unit | `uv run pytest tests/tools/test_check_workitem_structure.py tests/tools/test_manage_workitem_stage.py` | all pass |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: The direct route drops a check the procedure stage performed → **Mitigation**: Compare gate by gate in Phase 2.
- **Risk**: An author marks a large or open task `direct` → **Mitigation**: The checker refuses more than 3 rows and a blocking Unknown.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tool gates | Completed | — | 20261223-094845 |  |
| 2 | Instructions | Completed | — | 20261223-094845 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094607_1_tools__workitem_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094607_2_tools_check_workitem_structure.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094607_3_tools_manage_workitem_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094607_6_templates_plan.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_7_skills_issue-to-plan_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_8_skills_issue-to-plan_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_9_skills_code-implementation_workflow-direct.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_10_skills_code-implementation_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_11_skills_plan-to-implementation-procedure_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_12_routing.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-094607_13_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231318
- **Evidence revision**: fa81f5246c91033496a8ae3aefca975d130b91b4
- **Related target files**: `tools/_workitem_route.py`, `tools/check_workitem_structure.py`, `tools/manage_workitem_stage.py`, `tests/tools/test_check_workitem_structure.py`, `tests/tools/test_manage_workitem_stage.py`, `templates/plan.md`, `skills/issue-to-plan/SKILL.md`, `skills/issue-to-plan/workflow-edge.md`, `skills/code-implementation/workflow-direct.md`, `skills/code-implementation/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `routing.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: entry condition | `tools/_workitem_route.py` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: entry condition | `tools/check_workitem_structure.py` | 1 | AC-1 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria: archive tools | `tools/manage_workitem_stage.py` | 1 | AC-3 | `tests/tools/test_manage_workitem_stage.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: entry condition | `tests/tools/test_check_workitem_structure.py` | 1 | AC-1 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria: archive tools | `tests/tools/test_manage_workitem_stage.py` | 1 | AC-3 | `tests/tools/test_manage_workitem_stage.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: entry condition | `templates/plan.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: plan content | `templates/plan.md` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: implementation accepts the plan | `skills/issue-to-plan/SKILL.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: entry condition | `skills/issue-to-plan/workflow-edge.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: plan content | `skills/issue-to-plan/workflow-edge.md` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: implementation accepts the plan | `skills/code-implementation/workflow-direct.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: implementation accepts the plan | `skills/code-implementation/SKILL.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: implementation accepts the plan | `skills/plan-to-implementation-procedure/SKILL.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: implementation accepts the plan | `routing.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: entry condition | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria: archive tools | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094607 -->
