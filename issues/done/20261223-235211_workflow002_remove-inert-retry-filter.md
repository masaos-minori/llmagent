# Remove the no-auto-retry filter that never filters

## Priority
Low

## Summary
Replay directive reconstruction filters out states its own query cannot return.

## Background
- `reconstruct_replay_directives` selects `state='interrupted'`, while the filtered set contains only `outcome_unknown`; other uses are tests.

## Problem
An inert filter reads as a safety control.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Return the mapped rows directly and delete the filter. Keep the safety property by testing that an outcome-unknown row is never returned.

## Target Files or Areas
- `scripts/agent/workflow/tool_call_state_ops.py`
- `scripts/agent/mcp_call_recovery.py`
- `scripts/agent/workflow/workflow_engine.py`

## Required Changes
- Delete the three symbols and fix the docstrings in `tool_call_state_ops.py`, `mcp_call_recovery.py`, and `workflow_engine.py`.
- Remove the two helper-only tests; keep the existing query-level tests in `test_workflow_state_store.py`, which already assert that an `outcome_unknown` row yields no directive.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- An outcome-unknown row is not reconstructed as a replay directive.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None found.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-235211
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `scripts/agent/mcp_call_recovery.py`, `scripts/agent/workflow/workflow_engine.py`
