# retry_once_with_delay keeps a first-attempt path no production caller uses

## Priority
Low

## Summary
Remove the `skip_first_attempt` option and the unused `TypeVar` from `scripts/agent/shared/retry_helper.py`.

## Background
Found by a `python-code-review` pass requested on 2026-12-24 (refactoring policy: remove unneeded and backward-compatibility-only code, merge files of 2 KB or less, keep documentation in step). Claims were checked against HEAD `323f8ae1e` with `rg` over `scripts/`, `tests/`, `docs/`, and `tools/`.

## Problem
Both production calls in `scripts/agent/startup_mcp_starter.py` pass `skip_first_attempt=True` (`rg -n 'retry_once_with_delay|skip_first_attempt' scripts`), so the immediate first call and its warning log never run. The module also declares `T = TypeVar("T")` while the function uses the PEP 695 `[T]` parameter.

## Reason for Change
The owner asked for this refactoring pass; the code described above adds maintenance cost or misleads a reader.

## Implementation Intent
Make the helper always wait and then call once. Keep the function name, the interrupt behavior, and the exception rebuilding.

## Target Files or Areas
- `scripts/agent/shared/retry_helper.py`
- `scripts/agent/startup_mcp_starter.py`
- `tests/agent/test_retry_helper.py`
- `tests/agent/test_startup_mcp_lifecycle.py`

## Required Changes
- Remove the `skip_first_attempt` parameter, the first-attempt branch, and the module-level `TypeVar`.
- Drop the argument at both call sites.
- Update tests that exercise the removed branch.

## Constraints
- The delay, shutdown race, fatal prefix, secret masking, and exception type preservation must not change.

## Acceptance Criteria
- `rg -n 'skip_first_attempt|TypeVar' scripts/agent` finds nothing.
- Startup retry tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
Targeted tests `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`, then the full suite.

## Documentation Impact
`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` and `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` cite the function name; check that their behavior statements stay true.

## Out of Scope
- `interruptible_sleep`.
- `scripts/agent/http_lifecycle_health_checker.py`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including `patch()` strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-191426
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_retry_helper.py`, `tests/agent/test_startup_mcp_lifecycle.py`
