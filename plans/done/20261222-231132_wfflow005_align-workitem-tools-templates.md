## Goal
- A plan and a procedure written from the templates and tools are accepted without a hand-written script.

## Priority
Medium

## Scope
- **In-Scope**: `AC-n` form in the plan template; derivable Traceability fields in the procedure scaffold; documented step verbs and `--columns` keys.
- **Out-of-Scope**: Redesigning work-item formats; changing the verdict logic of `tools/propose_step_mapping.py`.
- **Dependencies**: N/A: none

## Background
A 2026-12-22 review of one week of the flow found three gaps between the work-item tools and their templates.

## Problem
A correct-looking document is rejected, or needs a script to finish.

## Reason for Change
Each plan and procedure pays the cost.

## Implementation Intent
Document the accepted forms in the templates, fill derivable fields at scaffold time, and pin the documented verb list to the tool with a test.

## Requirements
- `REQ-001`: The plan template states the `AC-n` acceptance bullet form.
- `REQ-002`: A scaffolded procedure holds the source plan, source issue, generated time, related target, and requirement id.
- `REQ-003`: The template guidance lists the accepted first verbs of a step checklist item.
- `REQ-004`: The `--columns` keys `source`, `status`, and `test` are documented.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/plan.md` | Modify the Acceptance Criteria guidance and the Implementation steps guidance | The template does not ask for `AC-n` and lists no verbs | `REQ-001`, `REQ-003` | `_ACCEPTANCE_BULLET` in `tools/_workitem_markdown.py` matches only `AC-n`; `## Acceptance Criteria` in `templates/plan.md` asks only for a Requirement ID (checked in Step 3) | N/A: template | Verified |
| `templates/requirement-traceability.md` | Modify the Notes section | The `--columns` keys are documented nowhere in a template | `REQ-004` | `_COLUMN_KEYS` in `tools/generate_requirement_traceability.py` (checked in Step 3) | N/A: template | Verified |
| `tools/generate_workitem.py` | Modify `render_implementation_procedure` and `generate_all_rows` to fill the derivable fields | The scaffold leaves placeholders | `REQ-002` | `render_implementation_procedure` and `apply_companions` in `tools/generate_workitem.py` (checked in Step 3) | `tests/tools/test_generate_workitem.py` | Verified |
| `tests/tools/test_generate_workitem.py` | Modify by adding field assertions and updating the unchanged-skeleton assertion | New behavior needs tests | `REQ-002` | `TEMPLATE_PLAN` and the procedure-mode tests in `tests/tools/test_generate_workitem.py` (checked in Step 3) | itself | Verified |
| `tests/tools/test_propose_step_mapping.py` | Modify by adding the verb-list and `AC-n` form tests | The documented list must not drift | `REQ-001`, `REQ-003` | `MODIFY_VERBS`, `CHECK_VERBS`, `_item_kind` in `tools/propose_step_mapping.py` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/propose_step_mapping.py` | Source of the verb tuples. | `REQ-003` |
| `tools/_workitem_markdown.py` | Source of the acceptance bullet rule. | `REQ-001` |
| `tools/generate_requirement_traceability.py` | Source of the `--columns` keys. | `REQ-004` |
| `tools/generate_procedures_from_spec.py` | Rewrites the Traceability bullets after scaffolding; must still find one line of each. | `REQ-002` |
| `tools/generate_repeated_procedures.py` | Builds its own Traceability block; not affected. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A plan written from the template yields a filled acceptance column.
- `AC-2` (`REQ-002`): A scaffolded procedure has no derivable placeholder.
- `AC-3` (`REQ-003`): The documented list equals `MODIFY_VERBS` plus `CHECK_VERBS`, so `Settle` and `Event-synchronize` are excluded by rule.
- `AC-4` (`REQ-004`): The requirement traceability template names the three keys.

## Tests
- `REQ-001`: a test builds a plan whose bullets follow the template form and asserts a filled column.
- `REQ-002`: tests in the generator test file assert each field, with and without companions.
- `REQ-003`: a test compares the guidance list with the two tuples.
- `REQ-004`: `run_validation_gates.py` passes on the template.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- Other plans that edit `templates/plan.md` (Baseline acceptance criteria, Widen test impact scan, Skip procedure for small tasks) edit other sections; the overlaps are compatible.
- `templates/plan.md` has 3714 B of size headroom. This plan uses at most 900 B of it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/plan.md` | Modify | Medium | 11 | High | not applicable |
| `templates/requirement-traceability.md` | Modify | Low | 1 | High | not applicable |
| `tools/generate_workitem.py` | Modify | Medium | 2 | High | not applicable (rsynced) |
| `tests/tools/test_generate_workitem.py` | Modify | Low | 2 | High | not applicable |
| `tests/tools/test_propose_step_mapping.py` | Modify | Low | 2 | High | not applicable |

## Design
- Keep the existing bracket line of `## Acceptance Criteria`: `plan_bracket_lines` derives the leftover rule from it. Add the `AC-n` form in the guidance text and as an example bullet.
- Verbs: document the accepted list instead of adding `settle` and `event-synchronize`. An open verb list cannot be closed by adding words.
- Scaffold: read `Source issue` from the Plan with the existing field reader, and the requirement ids from the target row whose `File Path` equals the target. A value that cannot be derived keeps its placeholder.
- Apply the fill on every procedure scaffold path. `generate_all_rows` builds its skeleton without calling `render_implementation_procedure`, so both call one shared helper.
- Architecture and dependency analysis: `tools/generate_procedures_from_spec.py` imports the generator and rewrites the four bullets by label, so prefilled lines stay compatible. Operational inspection: no service, port, or database is involved.
- Consumer scan: no symbol is removed or renamed. Module size: `tools/generate_workitem.py` is 28518 B of 32768 B; extract a helper module if the change passes the gate (fallout amendment).

## Implementation steps
1. **Phase 1: Templates**
   - [ ] Update the Acceptance Criteria and Implementation steps guidance in `templates/plan.md` (REQ-001, REQ-003).
   - [ ] Add the `--columns` keys to the Notes of `templates/requirement-traceability.md` (REQ-004).
2. **Phase 2: Scaffold fields**
   - [ ] Update `render_implementation_procedure` and `generate_all_rows` in `tools/generate_workitem.py` to fill the derivable fields (REQ-002).
   - [ ] Add the field tests to `tests/tools/test_generate_workitem.py` (REQ-002).
3. **Phase 3: Pinned documentation and validation**
   - [ ] Add the verb-list and `AC-n` form tests to `tests/tools/test_propose_step_mapping.py` (REQ-001, REQ-003).
   - [ ] Run `uv run python tools/run_validation_gates.py` (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| generator | Unit | `uv run pytest tests/tools/test_generate_workitem.py` | all pass |
| verb list | Unit | `uv run pytest tests/tools/test_propose_step_mapping.py` | all pass |
| templates | Gate | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: The template exceeds its size ceiling → **Mitigation**: Run `tools/check_skill_size.py --headroom` before editing; stay under 900 B.
- **Risk**: `test_without_companion_the_scaffold_is_the_unchanged_skeleton` asserts that the scaffold equals the template skeleton → **Mitigation**: update that test to the filled form in the same phase.
- **Risk**: A prefilled field breaks a spec-driven generation → **Mitigation**: Run the tests of the spec generator with the generator tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Templates | Completed | — | 20261222-234214 |  |
| 2 | Scaffold fields | Completed | — | 20261222-234214 |  |
| 3 | Pinned documentation and validation | Completed | — | 20261222-234214 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-233141_01_templates_plan.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-233141_02_templates_requirement-traceability.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-233141_03_tools_generate_workitem.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-233141_05_tests_tools_test_propose_step_mapping.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225615_wfflow005_align-workitem-tools-templates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231132
- **Evidence revision**: f922e82e17321cb018b1a0f921ed91b116344c16
- **Related target files**: `templates/plan.md`, `templates/requirement-traceability.md`, `tools/generate_workitem.py`, `tests/tools/test_generate_workitem.py`, `tests/tools/test_propose_step_mapping.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: `AC-n` form | `templates/plan.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes: step verbs | `templates/plan.md` | 1 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Required Changes: `--columns` keys | `templates/requirement-traceability.md` | 1 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes: procedure scaffold | `tools/generate_workitem.py` | 2 | AC-2 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: procedure scaffold | `tests/tools/test_generate_workitem.py` | 2 | AC-2 | `tests/tools/test_generate_workitem.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: `AC-n` form | `tests/tools/test_propose_step_mapping.py` | 3 | AC-1 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: step verbs | `tests/tools/test_propose_step_mapping.py` | 3 | AC-3 | `tests/tools/test_propose_step_mapping.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-233141 -->
