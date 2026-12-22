## Goal
- The plan stage lists the tests that mock a changed class and one test for each branch the design adds.

## Priority
Medium

## Scope
- **In-Scope**: Mock-consumer search and its trigger; per-branch test rule in the plan template.
- **Out-of-Scope**: Running the full suite at plan time; changing `tools/scan_change_consumers.py`.
- **Dependencies**: N/A: none

## Background
A 2026-12-22 review found a change that broke five integration tests mocking the changed class, and another with untested branches (87% diff coverage against 90%).

## Problem
The consumer scan triggers on schema, public API, shared constant, removal, or rename, not on a method that a mock must provide.

## Reason for Change
Late failures cause out-of-scope edits and repeated full runs.

## Implementation Intent
Widen the scan trigger, use the existing scan tool with the class name plus a documented `rg` search, and ask for per-branch tests in the template.

## Requirements
- `REQ-001`: The consumer scan also triggers when a class that tests mock gains or changes a method, and it names the mock search.
- `REQ-002`: The plan template asks for one test per branch that the design adds.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify the Step 3 consumer scan trigger line, adding no bytes | The trigger omits mocked methods | `REQ-001` | `**Consumer scan**` line in Step 3; size equals the ceiling 39583 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/issue-to-plan/workflow-edge.md` | Modify the consumer scan section | It holds the procedure of the scan | `REQ-001` | `### Step 3: consumer scan` in `skills/issue-to-plan/workflow-edge.md` (checked in Step 3) | N/A: instruction text | Verified |
| `templates/plan.md` | Modify the Tests guidance | The template asks only for requirement-level tests | `REQ-002` | `## Tests` placeholder in `templates/plan.md` (checked in Step 3) | N/A: template | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/scan_change_consumers.py` | Its `patch-or-import` category already lists imports and quoted patch targets. | `REQ-001` |
| `skills/issue-to-plan/quickref.md` | Names the consumer scan; its wording stays correct. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The workflow names the mock search and its trigger.
- `AC-2` (`REQ-002`): The `## Tests` section of `templates/plan.md` states the rule.

## Tests
- `REQ-001`: `run_validation_gates.py` passes.
- `REQ-002`: plan scaffold tests pass.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- The overlaps with the plans wfflow005, wfflow002, and wfflow001 on these files edit other sections and are compatible.
- This plan uses at most 400 B of the size headroom of `templates/plan.md`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify | Medium | 25 | High | not applicable |
| `skills/issue-to-plan/workflow-edge.md` | Modify | Low | 6 | High | not applicable |
| `templates/plan.md` | Modify | Medium | 11 | High | not applicable |

## Design
- Search recipe: `uv run python tools/scan_change_consumers.py --seed <ClassName>` for imports and `patch(...)` targets, then `rg -n "\.<method>(\.(return_value|side_effect|assert\w*|call\w*|await\w*))|\.<method> = |def <method>\(|[\"']<method>[\"']|\b<method>=(Async|Magic)?Mock" tests/` for mocks and hand-written fakes that do not name the class. Measured on 2026-12-23 for `execute`: a plain `\.execute\b` search gives 1812 lines, this pattern 388.
- No tool change: the documented search is enough to start, as the Issue recommends.
- Predictable fallout: `workflow.md` must not grow. Path A: three files, no runtime interface change.

## Implementation steps
1. **Phase 1: Trigger and search**
   - [ ] Update the trigger line in Step 3 of `skills/issue-to-plan/workflow.md` without adding bytes (REQ-001).
   - [ ] Add the mock search to the consumer scan section of `skills/issue-to-plan/workflow-edge.md` (REQ-001).
2. **Phase 2: Test rule**
   - [ ] Add the per-branch test rule to the Tests guidance of `templates/plan.md` (REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail |
| template | Unit | `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_check_workitem_structure.py` | all pass |

## Risks
- **Risk**: The attribute search returns many unrelated lines → **Mitigation**: The scan stays a candidate list; the author classifies each hit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Trigger and search | Completed | — | 20261223-070638 |  |
| 2 | Test rule | Completed | — | 20261223-070638 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-065452_01_skills_issue-to-plan_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-065452_02_skills_issue-to-plan_workflow-edge.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-065452_03_templates_plan.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225613_wfflow003_widen-test-impact-scan.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231229
- **Evidence revision**: f922e82e17321cb018b1a0f921ed91b116344c16
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/workflow-edge.md`, `templates/plan.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: scan trigger | `skills/issue-to-plan/workflow.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes: scan trigger | `skills/issue-to-plan/workflow-edge.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: per-branch test rule | `templates/plan.md` | 2 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-065452 -->
