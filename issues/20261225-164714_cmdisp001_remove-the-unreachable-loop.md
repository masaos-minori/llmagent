# Remove the unreachable loop in CommandRegistry.dispatch

## Priority
Low

## Summary
Delete the second command loop in `CommandRegistry.dispatch`, which follows an unconditional `return False` and can never run.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/commands/`.

## Problem
In `scripts/agent/commands/registry.py`, `CommandRegistry.dispatch` matches `_COMMANDS`, returns `False`, and then has a second loop over `_COMMANDS` that branches on `cmd.prefix`. `uv run vulture scripts/agent/commands --min-confidence 100` reports `unreachable code after 'return'`. The dead loop describes a different matching rule (exact match for commands without arguments) from the live one.

## Reason for Change
The dead block reads as the dispatch contract and contradicts the docstring and the live behavior.

## Implementation Intent
Delete the unreachable statements only.

## Target Files or Areas
- `scripts/agent/commands/registry.py`

## Required Changes
- Remove everything in `dispatch` after the first `return False`.

## Constraints
- No behavior change: the live loop and the `dispatch` docstring stay as they are.
- `CommandDef.prefix` stays; `_run_matched_command` reads it.

## Acceptance Criteria
- `uv run vulture scripts/agent/commands --min-confidence 100` reports nothing.
- `tests/agent/commands` passes unchanged.

## Testing Expectations
`uv run pytest tests/agent/commands`, ruff, mypy. No new test: the removed code cannot execute.

## Documentation Impact
None expected; `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` describes `dispatch(line)` at the responsibility level only.

## Out of Scope
- Changing how commands are matched.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Delete only the unreachable lines.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164714
- **Related target files**: `scripts/agent/commands/registry.py`
