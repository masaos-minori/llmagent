# shell_run and trigger_workflow validators never run and one checks a field that does not exist

## Priority
Medium

## Summary
Remove the two handwritten validators that no request path calls, and make the Shell handler reject a non-list `argv` instead of splitting a string into characters.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
`CallToolRequest.validate_args()` is called only by the file, git, and web_search servers (`rg -n 'validate_args\(\)' scripts/mcp_servers`). The `shell_run` and `trigger_workflow` validators in `scripts/mcp_servers/tool_validators.py` therefore never run in production. The `trigger_workflow` validator requires `workflow_id`, while `TriggerWorkflowRequest` has `workflow`; calling it would reject every valid request. `ShellService.fmt_run_command()` passes `tuple(args["argv"])` to `ShellRunRequest`, so a string `argv` becomes a vector of characters instead of a validation error.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Delete the two dead validators. Let `ShellRunRequest` validate `argv` itself by passing the raw value. Cicd inputs stay validated by `TriggerWorkflowRequest` and the allowlist guards.

## Target Files or Areas
- `scripts/mcp_servers/tool_validators.py`
- `scripts/mcp_servers/shell/shell_service.py`
- `tests/mcp_servers/test_mcp_tool_validators.py`
- `tests/mcp_servers/shell/test_shell_mcp_service.py`

## Required Changes
- Remove `_validate_shell_run` and `_validate_trigger_workflow`.
- Stop coercing `argv` with `tuple()` before model validation.
- Replace the removed validator tests with model-level rejection tests.

## Constraints
- A valid request must behave exactly as before.
- No validator may be newly wired into a request path.

## Acceptance Criteria
- A string `argv` is rejected before any command is authorized or run.
- The `git_commit` and `git_push` validators still run.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
Tests for a string `argv`, an empty `argv`, an empty token, and a blank workflow name; `tests/mcp_servers/`.

## Documentation Impact
Check `docs/22_mcp/` for statements that name these two validators.

## Out of Scope
- Adding `validate_args()` calls to other servers.
- Command allowlist policy.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none. Verified 2026-12-24: `normalize_vector` in `scripts/mcp_servers/shell/shell_models.py` rejects an empty vector, a non-string token, and an empty token, so the removed `shell_run` validator adds no rule.

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191428
- **Related target files**: `scripts/mcp_servers/tool_validators.py`, `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/test_mcp_tool_validators.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
