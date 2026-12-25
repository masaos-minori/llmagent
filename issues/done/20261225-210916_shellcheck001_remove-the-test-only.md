# Remove the test-only ShellService check methods

## Priority
Low

## Summary
`ShellService._check_command` and `_resolve_cwd` have no production caller. Point their tests at the functions the execution plan uses and delete the methods.

## Background
`run_command` and `fmt_run_command` use `_build_execution_plan()`.

## Problem
`rg '_check_command|_resolve_cwd' scripts` finds only the definitions and a docstring in `shell_execution_plan.py` that says both paths call `_check_command`. `_validate_arg_shape` is a one-line wrapper of `check_argument_shape` that exists for these two callers.

## Reason for Change
Security tests exercise a second entry point that production does not run.

## Implementation Intent
Test `build_execution_plan` or `check_argument_shape` and `resolve_plan_cwd` directly, then delete the two methods and the wrapper.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_service.py`
- `scripts/mcp_servers/shell/shell_execution_plan.py`
- `tests/mcp_servers/shell`

## Required Changes
- Retarget the tests in `test_shell_command_arg_contract.py` and `test_shell_mcp_service.py`.
- Delete `_check_command`, `_resolve_cwd` and `_validate_arg_shape`.
- Fix the docstring.

## Constraints
Decision: tests call `normalize_vector()` plus `check_argument_shape()`, the two steps `_check_command` ran, so no assertion depends on a later plan stage.
Every current accept and reject case stays covered with the same exception type and reason code. The plan's stage order is unchanged.

## Acceptance Criteria
- `rg '_check_command|_resolve_cwd|_validate_arg_shape' scripts tests` finds nothing.
- The number of accept/reject cases is not reduced.
- Shell tests pass.

## Testing Expectations
`uv run pytest tests/mcp_servers/shell`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated reference if it lists the methods.

## Out of Scope
Argument contracts and CWD rules.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Never weaken an assertion.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210916
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `scripts/mcp_servers/shell/shell_execution_plan.py`, `tests/mcp_servers/shell`
