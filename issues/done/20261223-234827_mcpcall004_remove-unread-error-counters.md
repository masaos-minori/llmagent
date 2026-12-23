# Remove the unread per-server transport error counters

## Priority
Low

## Summary
The transport invoker counts errors that nothing reads.

## Background
- `get_error_counters` has no caller and no production code reads `stat_tool_errors` or `stat_transport_errors` of the invoker; `ctx.stats.stat_tool_errors` is a different, live counter.

## Problem
Dead bookkeeping documented as a diagnostic.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the accessor, both dictionaries, and the increments.

## Target Files or Areas
- `scripts/shared/tool_transport_invoker.py`
- `docs/22_mcp`

## Required Changes
- Delete the counters and the accessor.
- Update the tests that assert on them and the document section.

## Constraints
- `ctx.stats` counters are unchanged.

## Acceptance Criteria
- No reference to the accessor or dictionaries remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Remove the per-server error counter section and the counter mentions in `mcp_02_03`, `mcp_03_03`, `mcp_03_04`, `mcp_06_06`, `mcp_06_10`, and `shared_03_03`.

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
- **Generated at**: 20261223-234827
- **Related target files**: `scripts/shared/tool_transport_invoker.py`, `docs/22_mcp`
