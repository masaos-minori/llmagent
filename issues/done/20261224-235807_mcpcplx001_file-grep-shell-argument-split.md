# split the file grep walk and shell argument check

## Priority
Medium

## Summary
Separate traversal limits from matching in grep, and flag, count and subcommand rules in the shell argument check.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`_collect_grep_matches` (complexity 13) and `check_argument_shape` (complexity 16) mix several rules in one body. Neither is covered by the open mcpsrv Plans.

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/mcp_servers/file/read_business.py`
- `scripts/mcp_servers/shell/shell_execution_plan.py`

## Required Changes
- Extract per-file line matching from the grep walk.
- Extract flag, positional-count and subcommand checks from `check_argument_shape`, keeping their order.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- Both functions pass C901 and PLR0912.
- Denial order, messages, reason codes and truncation reasons are unchanged.

## Testing Expectations
Full test run; ruff, mypy.

## Documentation Impact
None.

## Out of Scope
The shell contract table and file limits.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235807
- **Related target files**: `scripts/mcp_servers/file/read_business.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`
