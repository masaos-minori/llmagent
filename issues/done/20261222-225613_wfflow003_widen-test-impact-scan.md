# Find the tests a behavior change affects before implementation

## Priority
Medium

## Summary
Extend the plan-stage consumer scan to mocked consumers, and require one test per new branch.

## Background
Found in a 2026-12-22 review of one week of the issue, plan, and implementation flow (two session logs from that day, plus git history and work items).

- `Operationally observed`: a change broke five integration tests that mock the changed class with `MagicMock`; the procedure did not list them.
- `Operationally observed`: another change added branches with no listed test, and diff coverage was 87% against a 90% threshold.
- `Explicit in docs`: the consumer scan in `skills/issue-to-plan/workflow.md` Step 3 triggers on schema, public API, shared constant, removal, or rename, not on a new method that a mock must provide.

## Problem
The affected tests are found only by the full suite, after implementation.

## Reason for Change
Late failures cause out-of-scope edits and repeated full runs.

## Implementation Intent
Add a search for tests that mock the changed class, and make the plan list a test for each branch its design adds.

## Target Files or Areas
- `skills/issue-to-plan/workflow-edge.md`
- `tools/scan_change_consumers.py`
- `templates/plan.md`

## Required Changes
- Extend the scan trigger to a method that a mocked class gains or changes.
- Add the per-branch test rule to the plan's test section.

## Constraints
- The scan stays a candidate list, not proof of absence.

## Acceptance Criteria
- The workflow names the mock search and its trigger.
- The plan template asks for a test per new branch.

## Testing Expectations
- Tool tests if the scan tool changes.
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and template files only.

## Out of Scope
- Running the full suite at plan time.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: whether the scan tool can find mock constructions, or a documented `rg` search is enough (recommended start).

## AI Implementation Instruction
- Start with the documented search before changing the tool.

## Verification Results
Checked on 2026-12-22 at `f922e82e1`.

- `Explicit in docs`: the consumer scan trigger does not name a method that a mocked class gains or changes.
- `Verified by command`: `tools/scan_change_consumers.py --seed <ClassName>` already lists test imports and quoted `patch(...)` targets of the class. No tool change is needed.
- A plain `MagicMock()` that does not name the class is found only by the attribute name.
- The observed counts (five tests, 87%) were not re-checked.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-225613
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`, `tools/scan_change_consumers.py`, `templates/plan.md`
