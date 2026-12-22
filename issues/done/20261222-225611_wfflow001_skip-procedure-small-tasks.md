# Let a small plan be implemented without a procedure document

## Priority
Medium

## Summary
Allow a Path A plan with no open design decision to go straight to code implementation.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Verified by command`: `git log --since=2026-12-15 --numstat` shows about 203,000 added lines under `issues/`, `plans/`, and `implementations/`, and about 23,000 under `scripts/` and `tests/`.
- `Operationally observed`: three Path A tasks of 2026-12-22 each restated one change in an issue, a plan, and a procedure, and verified it at each stage.

## Problem
A small change pays for a third document and a third verification pass that add little.

## Reason for Change
The cost repeats on every small task.

## Implementation Intent
Add one explicit route from a frozen Path A plan to implementation. The plan then carries the per-file method that only the procedure holds today.

## Target Files or Areas
- `skills/issue-to-plan/SKILL.md`
- `skills/plan-to-implementation-procedure/SKILL.md`
- `skills/code-implementation/workflow.md`
- `templates/plan.md`
- `routing.md`

## Required Changes
- Define the entry condition: Path A and no open design decision.
- State what the plan must hold instead of a procedure.
- Make code implementation accept such a plan, including stale detection, validation, and archiving.

## Constraints
- Every current gate still applies to the direct route.
- Path B keeps the three stages.
- Skill size ceilings hold.

## Acceptance Criteria
- The entry condition is testable from the plan text alone.
- A trial on two or three small tasks records what was lost without the procedure.
- The archive tools and structure checks accept a plan with no procedure.

## Testing Expectations
- Tool tests for any changed checker or finishing tool.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and template files only; no `docs/` change expected.

## Out of Scope
- Changing Path B.
- Removing the procedure stage.

## Dependencies
Depends on: issues/20261222-225615_wfflow005_align-workitem-tools-templates.md is recommended first, not required.

## Unresolved Questions
- `Needs confirmation`: which tools require a procedure document before a plan can be archived.
- Owner decision: adopt the route after a trial (recommended) or at once.

## AI Implementation Instruction
- Run the trial before writing a permanent rule.
- Do not weaken any verification step.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Verified by command`: the line counts hold (about 203,000 and 23,000, with git rename detection).
- `Explicit in code`: no tool requires a procedure to archive a Plan. `close-plan` refuses only unrecorded procedures that exist. `tools/finalize_procedures.py` exits 1 for a Plan without procedures. `tools/check_workitem_traceability.py` only reports `no-procedure-yet`.
- `Explicit in code`: `close-plan` does not check `Pending` Execution Status rows. The direct route needs that gate.
- `Explicit in code`: a Plan has no field that records Path A or Path B. The entry condition is not testable today.
- `Verified by command`: `skills/code-implementation/workflow.md`, `skills/issue-to-plan/workflow.md`, and `skills/plan-to-implementation-procedure/workflow.md` have 0 B of size headroom. New text needs another file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225611
- **Related target files**: `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/workflow.md`, `templates/plan.md`, `routing.md`
