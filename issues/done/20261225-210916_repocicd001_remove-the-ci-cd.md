# Remove the CI/CD service dependency on the concrete backend for repo splitting

## Priority
Low

## Summary
`CiCdService._parse_repo` reaches into concrete backends to split `owner/repo`. Move the split to one plain function.

## Background
`CiCdService` otherwise depends only on the `CiBackend` protocol.

## Problem
`_parse_repo` imports `GitHubActionsCompositeBackend` inside the function and calls its `_split_repo`, which imports `GitHubActionsBackend` inside the function and calls its `_split_repo`. No production backend code calls either `_split_repo`.

## Reason for Change
The business layer depends on a concrete backend through two private methods.

## Implementation Intent
Keep one split function in a module both layers may import (for example `cicd_models.py`) and call it from the service.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_service_business.py`
- `scripts/mcp_servers/cicd/cicd_service_github_actions.py`
- `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`
- `scripts/mcp_servers/cicd/cicd_models.py`
- `tests/mcp_servers/cicd`

Verified 2026-12-25: `canonical_repo_key()` in `cicd_models.py` already repeats the same part-count check and message, so it uses the one split function too.

## Required Changes
- Move the split logic and its part-count check.
- Delete both `_split_repo` methods and retarget their tests.

## Constraints
Same `CicdValidationError` message for a bad slug; repo allowlist check stays before the split.

## Acceptance Criteria
- `rg _split_repo scripts/mcp_servers/cicd tests/mcp_servers/cicd` finds no method on a backend.
- `cicd_service_business.py` imports no concrete backend.
- CI/CD tests pass.

## Testing Expectations
`uv run pytest tests/mcp_servers/cicd`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated reference if it lists the methods.

## Out of Scope
Other backend delegation.

## Dependencies
Implement after `cicdpath001` (same module).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Behavior-preserving.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210916
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `tests/mcp_servers/cicd`
