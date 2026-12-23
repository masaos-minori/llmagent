# Add the issue-to-plan Step 8a content checks to finalize_plan.py

## Priority
Medium

## Summary
`finalize_plan.py` runs the backtick wrap, the structure check and the path audit. Step 8a of `issue-to-plan` lists six more content checks that the AI performs by hand. Automate the ones that can be checked mechanically.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). The tool's own description says it runs three acceptance checks (`tools/finalize_plan.py` module docstring, `Explicit in code`). `skills/issue-to-plan/workflow.md` Step 8a (lines near 481-506) lists, by hand: Affected areas files are a subset of the targets, every Risk has a Mitigation, rows are ordered and cited in row order, every requirement is linked to a step, an acceptance criterion and a test, and no "N/A" collapse in a Path B Plan (`Needs confirmation`: reported by a reviewer; the list was not re-read). `tools/fill_affected_areas.py` and `tools/fill_plan_traceability_columns.py` already compute related columns.

## Problem
Six checks depend on the AI reading its own Plan, which costs tokens and is the step where a missed item reaches the approved Plan.

## Reason for Change
These are deterministic checks on a table structure; a tool is cheaper and more reliable than a manual pass.

## Implementation Intent
Classify the six checks as mechanical or judgment. Implement the mechanical ones as a `--content` stage of `finalize_plan.py` (or as additions to `check_workitem_structure.py`) that prints findings per check, and leave the judgment checks in the workflow text.

## Target Files or Areas
- `tools/finalize_plan.py`
- `tools/check_workitem_structure.py` (only if the checks fit there)
- `tests/tools/` tests
- `skills/issue-to-plan/workflow.md` Step 8a, `quickref.md`
- `tools/TOOL_DESCRIPTIONS.md` row

## Required Changes
- Read Step 8a and classify each check, recording the reason for any check left manual.
- Implement the mechanical checks with one finding line per violation.
- Reduce Step 8a to the remaining manual checks and the tool call.

## Constraints
- No check may silently pass on a table it cannot parse; an unparseable table is a finding.
- Existing Plans in `plans/done/` are not re-validated.

## Acceptance Criteria
- Each implemented check has a failing and a passing test case.
- Step 8a lists only the checks the tool does not cover.
- `uv run python tools/check_tool_descriptions_sync.py` reports no drift.

## Testing Expectations
- Unit tests per check, and a run over one open Plan.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`skills/issue-to-plan/` Step 8a and the tool description row.

## Out of Scope
- Judging whether a Plan's content is correct.
- Changing the Plan template.

## Dependencies
- issues/20261223-192405_wfimp011_plan-scaffold-guard-prefill.md edits `skills/issue-to-plan/workflow.md` as well; no order is required.

## Unresolved Questions
- How many of the six checks are mechanical: `Needs confirmation`; settled by the first Required Change.

## AI Implementation Instruction
Implement only the checks you classify as mechanical. Do not change the Plan template's columns.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: Step 8a lists the checks and `finalize_plan.py` runs none of them.
- Mechanical: Requirement Traceability columns filled; each REQ id present in Implementation steps, Acceptance Criteria and Tests or Validation plan; `Affected areas` files within the target rows with six columns filled; each `**Risk**` entry has a `**Mitigation**`; step citations follow target-row order.
- Judgment: the preserved-information list, whether the row order is the right implementation order, and the Path A collapse condition (a Plan does not record its Path).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192406
- **Related target files**: `tools/finalize_plan.py`, `skills/issue-to-plan/workflow.md`
