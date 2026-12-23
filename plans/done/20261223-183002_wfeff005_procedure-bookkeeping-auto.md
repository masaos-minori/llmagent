## Goal
- Generated procedures carry the correct `Release unit` without a manual edit.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The Plan template, stale-reference rules, new-symbol automation, `generate_procedures_from_spec.py`.
- **Dependencies**: N/A: none. `tools/TOOL_DESCRIPTIONS.md` is also a row of the wfeff004 Plan; the edits are in different table rows.

## Background
`generate_procedures_from_spec.py` already fills the line. `finalize_procedures.py --apply` already adds `(new)` to names a document creates.

## Problem
`generate_workitem.py` and `generate_repeated_procedures.py` leave the default, which `append_plan_work_items.py` rejects for a row in a unit.

## Reason for Change
Each failure costs a revision of every procedure of the Plan.

## Implementation Intent
Derive the unit from the Plan in the two generators that lack it, with the readers the acceptance check uses.

## Requirements
- `REQ-001`: A row whose citing phases belong to exactly one unit gets that unit in single and `--all-rows` generation.
- `REQ-002`: Repeated-row generation applies the same rule.
- `REQ-003`: A row in several units keeps the default and the tool prints the candidates; a Plan without units is unchanged.
- `REQ-004`: The skill states which bookkeeping is automatic and which is manual.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/generate_workitem.py` | Modify `render_implementation_procedure` and `generate_all_rows` to fill the unit. | Neither fills it. | REQ-001, REQ-003; AC-1, AC-3 | `tools/generate_workitem.py` `fill_traceability`; `tools/append_plan_work_items.py` `parse_phase_citations`, `parse_release_units`, `_phase_findings` (checked in Step 3) | `tests/tools/test_generate_workitem.py` | Verified |
| `tools/generate_repeated_procedures.py` | Modify `render_document` to fill the unit. | It copies the template line. | REQ-002, REQ-003; AC-1, AC-3 | `tools/generate_repeated_procedures.py` `render_document`, `run` (checked in Step 3) | `tests/tools/test_generate_repeated_procedures.py` | Verified |
| `tests/tools/test_generate_workitem.py` | Modify by adding unit fixtures. | No unit coverage for this generator. | REQ-001, REQ-003; AC-1, AC-3 | `tests/tools/test_generate_workitem.py` (checked in Step 3) | itself | Verified |
| `tests/tools/test_generate_repeated_procedures.py` | Modify by adding unit fixtures. | No unit coverage for this generator. | REQ-002, REQ-003; AC-1, AC-3 | `tests/tools/test_generate_repeated_procedures.py` (checked in Step 3) | itself | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify the Step 3c `Release unit` and names bullets. | They describe a manual fill. | REQ-004; AC-2, AC-4 | `skills/plan-to-implementation-procedure/workflow.md` bullet beginning "Fill the `Release unit` line" (checked in Step 3) | N/A: instruction file | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the two generator rows. | The rows must state the automatic fill. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` generator rows (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174404_wfeff005_procedure-bookkeeping-auto.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): For a two-unit Plan, generated procedures pass `append_plan_work_items.py --dry-run` with no `Release unit` edit.
- `AC-2` (`REQ-004`): The skill says that `(new)` for created names comes from `finalize_procedures.py --apply`, an earlier sibling resolves automatically, and a later-sibling declaration needs a row or declaration change.
- `AC-3` (`REQ-003`): For a Plan without units the output is byte-identical to today's.
- `AC-4` (`REQ-004`): `uv run python tools/run_validation_gates.py` passes, including the skill size check.

## Tests
- `REQ-001`, `REQ-003`: fixtures with two units, no unit, and a row cited by two units.
- `REQ-002`: the same fixtures through the repeated generator.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.
- Overlap judged compatible on `tools/TOOL_DESCRIPTIONS.md` (wfeff004, wfeff006, wfeff008 edit other rows). `skills/plan-to-implementation-procedure/workflow.md` is also edited by the wfeff007 Plan, in another section; implement this Plan first.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/generate_workitem.py` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `tools/generate_repeated_procedures.py` | Modify | Low | 5 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_workitem.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_generate_repeated_procedures.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | 26 | High (98% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 141 | High (100% single author) | not applicable (not rsynced) |

## Design
Put one helper in `generate_workitem.py` that returns the units whose phases cite the target, importing `parse_phase_citations` and `parse_release_units` from `append_plan_work_items.py` (no import cycle: that module does not import the generator). Call it only when the Plan declares units. Companion citations are not counted, matching `_phase_findings`. The Unresolved Question about new symbols is closed: the Plan records none.

## Implementation steps
1. **Phase 1: Add the helper and fill the unit in both generators**
   - [ ] Add the helper and fill the unit in both generators (REQ-001, REQ-002, REQ-003; `tools/generate_workitem.py`, `tools/generate_repeated_procedures.py`)
2. **Phase 2: Add the fixtures**
   - [ ] Add the fixtures (REQ-001, REQ-002, REQ-003; `tests/tools/test_generate_workitem.py`, `tests/tools/test_generate_repeated_procedures.py`)
3. **Phase 3: State the bookkeeping rules**
   - [ ] State the bookkeeping rules (REQ-004; `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/generate_workitem.py` | Unit | `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_generate_repeated_procedures.py -q` | pass | 54 and 12 tests passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: `workflow.md` grows past its size ceiling. → **Mitigation**: replace the manual-fill text instead of adding to it; likelihood medium.
- **Risk**: The generator and the check derive phases differently. → **Mitigation**: both use the same readers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and fill the unit in both generators | Completed | — | 20261223-190505 |  |
| 2 | Add the fixtures | Completed | — | 20261223-190505 |  |
| 3 | State the bookkeeping rules | Completed | — | 20261223-190505 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185614_01_tools_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185614_02_tools_generate_repeated_procedures.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185614_05_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-185614_06_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174404_wfeff005_procedure-bookkeeping-auto.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-183002
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `tools/generate_workitem.py`, `tools/generate_repeated_procedures.py`, `tests/tools/test_generate_workitem.py`, `tests/tools/test_generate_repeated_procedures.py`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/generate_workitem.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `tools/generate_repeated_procedures.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `tools/generate_repeated_procedures.py` | 1 | AC-1, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/tools/test_generate_workitem.py` | 2 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tests/tools/test_generate_workitem.py` | 2 | AC-1, AC-3 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes | `tests/tools/test_generate_repeated_procedures.py` | 2 | AC-1, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Derived from confirmed evidence |
| REQ-003 | Constraints | `tests/tools/test_generate_repeated_procedures.py` | 2 | AC-1, AC-3 | `tests/tools/test_generate_repeated_procedures.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-2, AC-4 | skill reference and size checks | Explicit in issue |
| REQ-004 | Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-4 | skill reference and size checks | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185614 -->
