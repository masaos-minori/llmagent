# Provide one command that finishes a plan after procedure generation and stops on the first failure

## Priority
Medium

## Summary
Step 4 of the procedure workflow needs four commands in a fixed order (acceptance check, work-item rows, step statuses, archive). Provide one command that runs them in order and stops at the first failure.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. The order is described over about 100 lines of prose and the text does not say that later commands must not run after an acceptance failure. In the batch, the author's own wrapper first archived a plan after its acceptance check had failed (the wrapper did not stop); the plan's step status had to be repaired afterwards.

## Problem
Order and stop conditions are implicit in prose; a small mistake archives a plan whose documents were not accepted.

## Reason for Change
Fewer commands per plan, and the archive can never run after a failed check.

## Implementation Intent
A tool or subcommand taking the plan, the timestamp prefix and the step numbers (or the proposal of issues/20261217-195116_wfimp005_step-mapping-proposal.md); it runs finalize, the work-item append, the step statuses and the archive in order, stops at the first non-zero result, and supports a dry run.

## Target Files or Areas
- New tool or subcommand (name to decide)
- `tools/finalize_procedures.py`, `tools/append_plan_work_items.py`, `tools/manage_workitem_stage.py` (callers)
- `skills/plan-to-implementation-procedure/workflow.md`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Implement the ordered run with stop-on-failure and a dry run.
- Replace the prose sequence in Step 4 by the command, keeping the rules it enforces.
- Add tests for a failure at each stage (nothing after it runs).

## Constraints
Must reuse the existing tools' logic, not copy it. The archive step must remain impossible after a failed check.

## Acceptance Criteria
- Running the command on a plan with a failing document stops before the work-item append and the archive.
- A passing plan ends with the plan archived and the steps set.
- Step 4 text is shorter and names the command.

## Testing Expectations
Unit tests with fixture plans and a failing acceptance check; run in dry run on a real plan.

## Documentation Impact
Step 4 of the workflow; the tool table.

## Out of Scope
Changing the individual tools' behavior; the implementation skill's close tools.

## Dependencies
- Depends on: issues/20261217-195113_wfimp002_finalize-hook-parity.md (the acceptance step should be complete first), issues/20261217-195116_wfimp005_step-mapping-proposal.md (step proposal; optional).

## Unresolved Questions
- Whether it is a new tool or a subcommand of `manage_workitem_stage.py`: undecided.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195117
- **Related target files**: `tools/finalize_procedures.py`, `tools/append_plan_work_items.py`, `tools/manage_workitem_stage.py` (callers), `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`
