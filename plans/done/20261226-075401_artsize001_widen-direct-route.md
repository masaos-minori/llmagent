## Goal
- An eligible small Plan takes the direct route unless its author states why not.

## Priority
Medium

## Scope
- **In-Scope**: Default route for Path A Plans of at most 3 rows, checker, template and skill text.
- **Out-of-Scope**: Raising the row limit; removing the procedure stage.
- **Dependencies**: Lands before the two other Plans that edit `templates/plan.md`.

## Background
Of 439 Plans dated 2026-12-23 to 2026-12-26, 188 had at most 3 target rows and 14 took the direct route.

## Problem
The route is opt-in, so eligible Plans still produce procedures.

## Reason for Change
174 small Plans did not use it, so the row limit is not the main exclusion.

## Implementation Intent
Require a route line on Path A Plans of at most 3 rows and make `direct` the documented default.

## Requirements
- `REQ-001`: A Plan with `**Task path**: A` and at most 3 target rows states `**Implementation route**`; the checker reports a missing line.
- `REQ-002`: `procedure` is valid on such a Plan only with a reason on the same line.
- `REQ-003`: The skill and template state that `direct` is the default and that every Plan records its task path.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_route.py` | Modify: extend `route_problems` with the two new findings. | `route_problems` accepts a missing route. | REQ-001, REQ-002 / AC-1, AC-2 | `route_problems` returns early when `route is None` (checked in Step 3) | `tests/tools/test_check_workitem_structure.py` | Verified |
| `tests/tools/test_check_workitem_structure.py` | Modify: add cases for a missing route and a reason-less `procedure`. | The new branches need tests. | REQ-001, REQ-002 / AC-1, AC-2 | Existing test module of the checker (checked in Step 3) | itself | Verified |
| `skills/issue-to-plan/workflow-edge.md` | Modify: rewrite `### Direct route` as the default with the exceptions. | It says opt-in. | REQ-003 / AC-3 | `### Direct route`; headroom 9253 B (checked in Step 3) | N/A: documentation or data | Verified |
| `skills/issue-to-plan/SKILL.md` | Modify: change the Path A sentence about the route. | It says a Plan may choose it. | REQ-003 / AC-3 | Sentence `A Path A Plan with no open design decision may choose` (checked in Step 3) | N/A: documentation or data | Verified |
| `templates/plan.md` | Modify: change the `Implementation route` guidance. | It says optional. | REQ-003 / AC-3 | Guidance bullet `Implementation route`; headroom 2115 B (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_workitem_structure.py` | Caller of `find_route_findings`; skips archived Plans. | REQ-001 |
| `skills/code-implementation/workflow-direct.md` | The route's gates stay unchanged. | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The checker reports a Path A Plan of 3 rows without a route line.
- `AC-2` (`REQ-002`): `procedure` without a reason is reported; with a reason it passes.
- `AC-3` (`REQ-003`): Skill and template call `direct` the default.

## Tests
Unit tests in the checker module for each new finding and for a Plan without a task path (REQ-001, REQ-002).

## Documentation Impact
N/A: skill, template, and tool files only.

## Assumptions
- The accepted reason form is `**Implementation route**: procedure - {reason}` on one line; the route token is followed by a space, so `procedure: reason` stays an unknown route.
- The field patterns in `tools/_workitem_route.py` use `\s*`, which crosses a line break and would read the next line as the value or the reason; they are narrowed to spaces and tabs (verification finding, inside REQ-002).
- The new findings need at least one target row and apply only to a Plan that records `**Task path**: A`; a Plan without the line stays valid.
- Owner decision: keep the limit of 3 rows (the recommendation was to decide after the count; the count shows the limit is not the main cause).
- A Plan without a `Task path` line stays valid, so existing Plans do not fail.
- Overlap judged compatible: the other Frozen Plans of this review (titles: push route, session worktree, direct route, plan status and deploy, batch skill, independent verification) change different sections of the shared files; `Depends on` bullets record the order where one is needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | How many of the 174 Plans had an interface or schema change. | Only 59 Plans record a task path. | Count again after the task path is recorded on every Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_route.py` | Modify | Medium | 1 | High | not applicable |
| `tests/tools/test_check_workitem_structure.py` | Modify | Low | 11 | High | not applicable |
| `skills/issue-to-plan/workflow-edge.md` | Modify | Low | 8 | High | not applicable |
| `skills/issue-to-plan/SKILL.md` | Modify | Low | 12 | High | not applicable |
| `templates/plan.md` | Modify | Medium | 15 | High | not applicable |

## Design
Task path: B (5 files). Scope of the finding is limited to Plans that record `Task path: A`; `check_workitem_structure.py` already skips archived Plans for route checks' non-archived kinds. The existing route regex reads the first token, so `procedure - reason` parses. Module size: `tools/_workitem_route.py` is small; skill headroom is recorded above.

## Implementation steps
1. **Phase 1**
   - [ ] Add the two findings in `tools/_workitem_route.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Add the tests in `tests/tools/test_check_workitem_structure.py` (REQ-001, REQ-002).
3. **Phase 3**
   - [ ] Rewrite the route section in `skills/issue-to-plan/workflow-edge.md` (REQ-003).
4. **Phase 4**
   - [ ] Change the routing sentence in `skills/issue-to-plan/SKILL.md` (REQ-003).
5. **Phase 5**
   - [ ] Change the template guidance in `templates/plan.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No Fail | Passed on the issue commit |
| All instruction files | Gate | `uv run python tools/check_skill_size.py` | No violation | Headroom recorded in the target rows |
| Checker code | Unit | `uv run pytest tests/tools/test_check_workitem_structure.py -q` | No failure | Existing modules: 267 passed with the gate runner tests |

diff-cover baseline: N/A: no `scripts/` Python target.

## Risks
- **Risk**: An open Plan that records Path A starts to fail. → **Mitigation**: Run the checker over `plans/` before the change; add the route line to any hit.
- **Risk**: Authors write `procedure` with a generic reason. → **Mitigation**: The reason is visible in the Plan; recount after two weeks.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two findings | Completed | — | 20261226-124405 |  |
| 2 | Add the tests | Completed | — | 20261226-124405 |  |
| 3 | Rewrite the route section | Completed | — | 20261226-124405 |  |
| 4 | Change the routing sentence | Completed | — | 20261226-124405 |  |
| 5 | Change the template guidance | Completed | — | 20261226-124405 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-123702_01_tools__workitem_route.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-123702_03_skills_issue-to-plan_workflow-edge.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-123702_04_skills_issue-to-plan_SKILL.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261226-123702_05_templates_plan.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-074451_artsize001_widen-direct-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-075401
- **Evidence revision**: f4aaa8bd39f9327bd25953010c16b4749c1af159
- **Related target files**: `tools/_workitem_route.py`, `tests/tools/test_check_workitem_structure.py`, `skills/issue-to-plan/workflow-edge.md`, `skills/issue-to-plan/SKILL.md`, `templates/plan.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes, Acceptance Criteria | `tools/_workitem_route.py` | 1 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `tools/_workitem_route.py` | 1 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes, Acceptance Criteria | `tests/tools/test_check_workitem_structure.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes, Acceptance Criteria | `tests/tools/test_check_workitem_structure.py` | 2 | AC-1, AC-2 | `tests/tools/test_check_workitem_structure.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/issue-to-plan/workflow-edge.md` | 3 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `skills/issue-to-plan/SKILL.md` | 4 | AC-3 | N/A | Explicit in issue |
| REQ-003 | Required Changes, Acceptance Criteria | `templates/plan.md` | 5 | AC-3 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-123702 -->
