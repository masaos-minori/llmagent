# Close plan status rows and track pending deployments

## Priority
High

## Summary
Archived plans keep unfinished status rows, and undeployed changes, including security fixes, are not listed anywhere.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Verified by command`: `grep -lE '^\|.*\| *(Pending|In Progress|Blocked) *\|'` over `plans/done/2026122[3-6]*` matches 75 plans, with 413 such rows (348 Pending, 65 In Progress).
- `Verified by command`: 240 of the rows are work item rows of type Procedure, and 24 of the 413 mention deploy. The rest include test, documentation, and verification steps.
- `Operationally observed`: batch reports recommended early deployment of security fixes and stated that no deployment was done.
- `Explicit in code`: `skills/issue-to-plan/workflow.md` requires a deploy step when `scripts/` or `config/` changes, and states that deploying is the user's decision.

## Problem
The archive cannot show what was really finished, and nobody can see what still waits for deployment.

## Reason for Change
Fixed vulnerabilities stay live until a deployment happens.

## Implementation Intent
Make archiving refuse or record unfinished rows, and move deployment out of the plan steps into one list of pending deployments.

## Target Files or Areas
- `tools/manage_workitem_stage.py`
- `skills/issue-to-plan/workflow.md`
- `skills/code-implementation/workflow.md`
- `templates/plan.md`

## Required Changes
- Find which archive path leaves rows unfinished and close that gap.
- Define one pending deployment list that marks security fixes.
- Remove the deploy step from plan completion.

## Constraints
- Deployment stays a user decision with its approval gate.
- Do not rewrite the status of archived plans without evidence.

## Acceptance Criteria
- A plan cannot be archived with an unexplained unfinished row.
- Undeployed changes are visible in one place.

## Testing Expectations
- Tool tests for the archive change.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and template files; the deploy skill if it updates the list.

## Out of Scope
- Automatic deployment.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: whether the listed rows were unfinished in fact or only not recorded.

## AI Implementation Instruction
- Sample archived plans against git history before choosing the fix.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074452
- **Related target files**: `tools/manage_workitem_stage.py`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, `templates/plan.md`
