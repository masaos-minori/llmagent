# Fill and check the Release unit field of generated procedures from the plan

## Priority
Medium

## Summary
The generator does not set the `Release unit` of a procedure document, so a plan with release units fails at the final acceptance step. Derive it from the plan, or fail at generation time.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. The generator rewrites four Traceability bullets and nothing about release units. For the flowrev008 plan, documents of phases that belong to a release unit were generated with `N/A`, and `append_plan_work_items.py` reported the mismatch only at the last step; the field was then fixed by hand in three documents.

## Problem
A mandatory field that the plan already determines is left to hand entry and checked late.

## Reason for Change
Late failure after all documents of a plan were written.

## Implementation Intent
Read the plan's `### Release units`, map each row to its phase through the Implementation steps that cite the row's file (the same mapping as issues/20261217-195116_wfimp005_step-mapping-proposal.md), and either fill the field or fail with a clear message when the spec block disagrees.

## Target Files or Areas
- `tools/generate_procedures_from_spec.py`
- `tests/tools/test_generate_procedures_from_spec.py`
- `tools/append_plan_work_items.py` (read only, for the rule it applies)

## Required Changes
- Parse the release unit definitions of the plan.
- Fill `**Release unit**` per block, or report a conflict between the spec block and the plan.
- Add tests with a plan that has a unit and a plan without.

## Constraints
A plan with `N/A: no release unit` must produce unchanged output.

## Acceptance Criteria
- Documents of rows in a release unit carry the unit name without hand editing.
- A conflicting hand-written value is reported at generation time.
- `append_plan_work_items.py` no longer reports a release unit mismatch for generated documents.

## Testing Expectations
Unit tests in the generator's test module; run `append_plan_work_items.py --dry-run` on generated output.

## Documentation Impact
The `tools/TOOL_DESCRIPTIONS.md` row if the grammar changes.

## Out of Scope
Changing the release unit rules; changing the plan template.

## Dependencies
- Related: issues/20261217-195112_wfimp001_companion-related-targets.md (land first; same file), issues/20261217-195116_wfimp005_step-mapping-proposal.md (shared row-to-phase mapping), issues/20261217-195119_wfimp008_spec-shared-defaults.md (same file).

## Unresolved Questions
- How a row that several steps cite is assigned to one phase: unknown; define while implementing.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195115
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/append_plan_work_items.py` (read only, for the rule it applies)
