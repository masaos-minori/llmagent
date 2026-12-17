# Let the procedure spec carry shared text and defaults for optional sections

## Priority
Medium

## Summary
Every procedure block in a spec repeats the same overview text and the same fixed sections. Add a shared block and defaults to the spec grammar so a plan's spec states them once.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. For each plan the same execution-order, Step 3a result and overlap-judgment text was repeated in every block, and four optional sections (alternatives, compatibility, rollback, security) were filled with the same short text. `templates/implementation-procedure.md` defines a lightweight fill for small rows, but the generator's spec grammar has no way to state shared content once.

## Problem
Spec size grows with the number of documents and carries identical text that must be kept consistent by hand.

## Reason for Change
Fewer tokens written per plan and fewer inconsistencies.

## Implementation Intent
Add to the grammar a shared block inserted into a named section of every block (for example Assumptions) and defaults for the optional sections when a block omits them; keep the whole-spec validation.

## Target Files or Areas
- `tools/generate_procedures_from_spec.py`
- `tests/tools/test_generate_procedures_from_spec.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Define the shared-block syntax and where it is inserted.
- Define defaults for the optional sections.
- Validate that a block overriding a default is accepted and that a block lacking a required section is still rejected.
- Add tests and update the tool description.

## Constraints
Existing specs must keep working unchanged. The generated documents must still satisfy the template.

## Acceptance Criteria
- A spec with a shared block yields documents containing it exactly once.
- A spec without the new syntax generates as before.
- Documents pass the structure, stale-reference and traceability checks.

## Testing Expectations
Unit tests in the generator's test module.

## Documentation Impact
The tool row and the spec grammar description.

## Out of Scope
Changing the template's required sections.

## Dependencies
- Related: issues/20261217-195112_wfimp001_companion-related-targets.md and issues/20261217-195115_wfimp004_release-unit-autofill.md (same file; land them first).

## Unresolved Questions
- Which sections should be allowed to default: unknown; propose from the generated batch.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195119
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`
