# Evaluate the shell security checks once per tool availability decision

## Priority
Low

## Summary
Make `_shell_tool_availability()` run `validate_shell_security()` once and reuse the result for both the failing-check list and the readiness prerequisites.

## Background
`shell_server.call_tool` and `list_tools` call `_shell_tool_availability()` for every request.

## Problem
`_shell_tool_availability()` calls `_shell_checks(cfg)` and then `_shell_prerequisites(cfg, ...)`, which calls `_shell_checks(cfg)` again. The checks look up the sandbox binary and the execution user, so each request repeats that work, and the two lists the function compares can come from different observations.

## Reason for Change
Redundant work on the request path, inside a function whose docstring promises that all readers see the same state.

## Implementation Intent
Compute the check list once per decision and pass it to the prerequisite builder. Keep per-request evaluation; do not cache across requests.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_server.py`

## Required Changes
- Let `_shell_prerequisites()` receive the computed check results.
- Compute them once in `_shell_tool_availability()`. `health()` already evaluates them once; it only passes its result to the new signature (verified: `health()` reaches `_shell_checks` only through `_shell_prerequisites`).

## Constraints
Checks stay evaluated on every availability decision and health call (no caching across requests). Availability results, reason texts and health body are unchanged.

## Acceptance Criteria
- A test counts exactly one `_shell_checks` call per `_shell_tool_availability()` call.
- Existing shell readiness, posture and endpoint tests pass.
- `uv run ruff check scripts/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, and `uv run lint-imports` pass.

## Testing Expectations
`tests/mcp_servers/shell/`; add the call-count test (`test_shell_health_posture.py` already stubs `_shell_checks`).

## Documentation Impact
Not required: no document states the evaluation count.

## Out of Scope
The checks themselves and the posture build at import.

## Dependencies
N/A: none. `plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md` excludes `shell_server.py`.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not introduce memoization or module-level caching.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-165154
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`
