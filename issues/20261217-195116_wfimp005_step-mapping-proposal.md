# Add a read-only tool that proposes which plan steps map to procedure documents

## Priority
Medium

## Summary
Step 4 of the procedure workflow requires deciding, per Execution Status step, whether the step modifies a file named in the plan. This was decided by hand for 20 plans. Add a read-only tool that proposes the mapping.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. The rule in Step 4 says only steps that modify a cited file are mapped, a step citing a companion maps to the code row's document, and an unclear step is treated as unmapped. `manage_workitem_stage.py set-step-status` and `set_step_status_batch.py` apply a decision but do not propose one.

## Problem
The mapping is repeated reasoning over the same table and prose; mistakes are possible and are only caught by the Plan Gap rule when a file is left unmapped.

## Reason for Change
Saves reasoning time and makes the decision reproducible.

## Implementation Intent
A read-only tool that, for one plan, prints per step the cited paths, mapped or unmapped, the reason, and the `set-step-status` command to run; and lists paths that no step modifies.

## Target Files or Areas
- New tool under `tools/` (name to decide)
- `tools/manage_workitem_stage.py` (read only, for the step-status command shape)
- `skills/plan-to-implementation-procedure/workflow.md`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Implement the proposal output with a stable format that issues/20261217-195117_wfimp006_single-finish-command.md can consume.
- Flag steps whose classification is uncertain instead of guessing.
- Describe the tool in the Step 4 text and the tool table.

## Constraints
Read-only; no plan edits. Must not decide for the operator when the text is ambiguous.

## Acceptance Criteria
- For the plans of the flowrev batch the proposal equals the hand decisions (verify on at least five plans).
- An unmapped file is reported as a Plan Gap candidate.
- The tool writes nothing.

## Testing Expectations
Unit tests with fixture plans: code step, companion step, check-only step, deploy step.

## Documentation Impact
Step 4 of the workflow and the tool table.

## Out of Scope
Applying the statuses; changing the Step 4 rules.

## Dependencies
- Related: issues/20261217-195117_wfimp006_single-finish-command.md (consumer), issues/20261217-195115_wfimp004_release-unit-autofill.md (shares the row-to-phase mapping).

## Unresolved Questions
- Whether a step that both runs checks and edits a file is classified as mapped: the current rule says yes if it modifies a cited file; confirm with the owner of the workflow.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195116
- **Related target files**: `tools/manage_workitem_stage.py` (read only, for the step-status command shape), `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`
