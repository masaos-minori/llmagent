# Reduce work item text for small changes by widening the direct route

## Priority
Medium

## Summary
Work item text is much larger than the code change it describes, and the direct route is rarely used.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Verified by command`: `git log --since=2026-12-23 --numstat -M` shows 262,642 added lines under `issues/`, `plans/`, and `implementations/`, and 39,821 under `scripts/` and `tests/`.
- `Verified by command`: `grep -l 'Implementation route\*\*: direct'` over the plans dated 2026-12-23 to 2026-12-26 matched 14 of 440.
- `Explicit in code`: `skills/issue-to-plan/workflow-edge.md` section Direct route allows it as an opt-in for a Path A plan with at most 3 target rows.

## Problem
Small changes still pay for a procedure document and a further verification pass.

## Reason for Change
The volume costs reading time and context in every session.

## Implementation Intent
Measure which condition excludes most plans, then relax that condition or make the route the default when the conditions hold.

## Target Files or Areas
- `skills/issue-to-plan/workflow-edge.md`
- `skills/code-implementation/workflow-direct.md`
- `tools/check_workitem_structure.py`

## Required Changes
- Count the excluded plans by entry condition.
- Decide the new condition from the count.
- Make the route the default for eligible plans.

## Constraints
- Keep every gate of the procedure route.
- Changes to interfaces or persisted schemas stay on the procedure route.

## Acceptance Criteria
- The count by condition is recorded.
- An eligible plan takes the direct route unless the author states why not.

## Testing Expectations
- Tool tests for any checker change.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill files only.

## Out of Scope
- Removing the procedure stage.

## Dependencies
N/A: none

## Unresolved Questions
- Owner decision: the new limit on target files (recommended: decide after the count).

## AI Implementation Instruction
- Do not weaken a verification step.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074451
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`, `skills/code-implementation/workflow-direct.md`, `tools/check_workitem_structure.py`
