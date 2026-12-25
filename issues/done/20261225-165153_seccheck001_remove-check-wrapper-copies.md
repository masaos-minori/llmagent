# Remove the five copies of the pass-through `_check` posture helper

## Priority
Low

## Summary
Construct `SecurityCheckResult` directly in the MCP startup checks and delete five identical `_check()` wrappers.

## Background
`rg -A14 "^def _check\(" scripts/mcp_servers` shows the same body in `file/common.py`, `git/git_security.py`, `cicd/cicd_service_guards.py`, `github/github_service_security.py` and `shell/shell_security_checks.py`: it forwards `check_id`, `status`, `reason_code` and `message` to the `SecurityCheckResult` constructor.

## Problem
The wrapper adds nothing: its docstring mentions shared default versions, but those are the dataclass field defaults (`scripts/shared/security/result_dto.py`). Five copies add an indirection to read through in every startup check.

## Reason for Change
Duplicate code and needless indirection are named targets of the refactoring policy.

## Implementation Intent
Replace each call with the constructor, preserving argument order and values, then delete the helpers.

## Target Files or Areas
- `scripts/mcp_servers/file/common.py`
- `scripts/mcp_servers/git/git_security.py`
- `scripts/mcp_servers/cicd/cicd_service_guards.py`
- `scripts/mcp_servers/github/github_service_security.py`
- `scripts/mcp_servers/shell/shell_security_checks.py`

## Required Changes
- Replace `_check(...)` calls with `SecurityCheckResult(...)`.
- Delete the five helpers.

## Constraints
Every check id, status, reason code, message and order must be unchanged. No security rule may change.

## Acceptance Criteria
- `rg -n "def _check\(" scripts/mcp_servers` finds nothing.
- The posture and security-validation suites pass without test edits.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/` posture and security-validation tests.

## Documentation Impact
Not required: no document names the helper.

## Out of Scope
`SecurityCheckResult`, the posture contract, and any check logic.

## Dependencies
Run after the `gitguard001` issue, which removes one call site in `git_security.py`.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Mechanical replacement only; do not restructure the check functions.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165153
- **Related target files**: `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/cicd/cicd_service_guards.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/shell/shell_security_checks.py`
