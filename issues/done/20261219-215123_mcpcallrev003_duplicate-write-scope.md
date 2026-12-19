# Single-source the synthetic `global:write` scope constant between scheduler and shared

## Priority
Low

## Summary
`scripts/agent/tool_scheduler.py` defines its own `_GLOBAL_WRITE_SCOPE` constant, duplicating the same constant and the same empty-scopes fallback that `shared/resource_scope.py` already applies when building a `ToolSpec`.

## Background
The scheduler module's own comment acknowledges that `resolve_resource_scopes()` applies the same fallback, and says the local copy exists only so directly-constructed `ToolSpec` instances behave the same way (`Explicit in code`).

## Problem
Two sources of truth for the synthetic scope can drift: a change to `shared/resource_scope.py` would leave the scheduler's conflict classification (`global_write_scope` reason label) inconsistent (`Explicit in code`, Confidence Medium for drift risk; High for the duplication).

## Reason for Change
Drift-prevention only; no behavior change is required today.

## Implementation Intent
Import the constant (or a shared helper) from `shared/resource_scope.py` in the scheduler, keeping the conflict-reason label semantics unchanged.

## Target Files or Areas
- `scripts/agent/tool_scheduler.py`
- `scripts/shared/resource_scope.py`

## Required Changes
- Remove the duplicate constant and reference the shared one.

## Constraints
- The import direction (`agent` importing `shared`) is already established; do not introduce a new boundary.
- The `global_write_scope` reason label must keep its current value.

## Acceptance Criteria
- `global:write` is defined in exactly one module.

## Testing Expectations
Existing scheduler and resource-scope tests keep passing.

## Documentation Impact
The scheduler comment explaining the duplicate constant must be updated or removed.

## Out of Scope
The fallback behavior itself; the conflict-graph algorithm.

## Dependencies
None.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Constant consolidation only.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215123
- **Related target files**: `scripts/agent/tool_scheduler.py`, `scripts/shared/resource_scope.py`
