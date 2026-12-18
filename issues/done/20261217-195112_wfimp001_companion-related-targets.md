# Write companion test files into Related target files when generating procedures

## Priority
High

## Summary
The spec-driven procedure generator records only the target file in the Traceability field `Related target files`, so every procedure document that has a `### Companion test files` section fails the traceability check. Make the generator write the target first and then each companion.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. The generator's `render_document` rewrites four Traceability bullets and sets `Related target files` to the block's own path only. `check_workitem_traceability.py` (`find_target_file_mismatches`) requires, for a document with companions, the target first and every companion listed. `templates/implementation-procedure.md` states the same contract. In the batch, 16 documents with companions passed `finalize_procedures.py` and were then rejected by the `workitem-traceability` pre-commit hook; they were corrected by hand.

## Problem
A generator that cannot produce a document accepted by the repository's own check forces a manual edit after generation, and the failure only appears at commit time.

## Reason for Change
Prevents a recurring manual fix and a late commit failure for every plan that has companion test rows.

## Implementation Intent
In the generator, derive the companion paths from the block's `### Companion test files` section (the checker already has an extractor for it) and write them after the target, in section order. Do not change the checker.

## Target Files or Areas
- `tools/generate_procedures_from_spec.py`
- `tests/tools/test_generate_procedures_from_spec.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Make `render_document` write the target path followed by each companion path in `Related target files`.
- Add tests: a block with two companions, a block with one, a block with none (unchanged output).
- Update the tool's row in `tools/TOOL_DESCRIPTIONS.md` if the described grammar or output changes.

## Constraints
The output for a block without companions must stay byte-identical. The checker's contract is not changed.

## Acceptance Criteria
- A generated document with companions passes `uv run python tools/check_workitem_traceability.py --active-only`.
- A document without companions is generated exactly as before.
- The new tests fail on the previous behavior.

## Testing Expectations
Unit tests in the generator's test module; `uv run python tools/check_workitem_traceability.py --active-only` on generated output; `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The `tools/TOOL_DESCRIPTIONS.md` row only, if its text changes.

## Out of Scope
Changing the traceability checker; changing the template; fixing already generated documents.

## Dependencies
- Related: issues/20261217-195115_wfimp004_release-unit-autofill.md and issues/20261217-195119_wfimp008_spec-shared-defaults.md also edit the generator; land this one first (it is the smallest and fixes a failing case).
- Related: issues/20261217-195113_wfimp002_finalize-hook-parity.md closes the gap that let this defect pass the finalize step.

## Unresolved Questions
- Whether any other generator output field has the same single-path assumption: unknown; check while implementing.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195112
- **Related target files**: `tools/generate_procedures_from_spec.py`, `tests/tools/test_generate_procedures_from_spec.py`, `tools/TOOL_DESCRIPTIONS.md`
