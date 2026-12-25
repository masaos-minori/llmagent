# Remove passthrough constructors and local imports in the GitHub service classes

## Priority
Low

## Summary
Delete `__init__` overrides that only call `super()`, restoring the base class config type, and move repeated local imports to module level.

## Background
`github_service_security.py` defines `__init__(self, gh, cfg: GitHubConfig)`.

## Problem
The file, issues, pull request, repository and business classes override `__init__` with only `super().__init__(gh, cfg)` and type `cfg` as `Any`. `github_service_security.py` repeats function-local imports from `github_models_config` although it already imports `GitHubConfig` from that module at the top.

## Reason for Change
The overrides remove type checking of the config, and the local imports suggest an import cycle that does not exist.

## Implementation Intent
Delete the overrides and hoist the imports.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_file.py`
- `scripts/mcp_servers/github/github_service_issues.py`
- `scripts/mcp_servers/github/github_service_pull_requests.py`
- `scripts/mcp_servers/github/github_service_repository.py`
- `scripts/mcp_servers/github/github_service_business.py`
- `scripts/mcp_servers/github/github_service_security.py`

## Required Changes
- Remove the five passthrough `__init__` methods.
- Move the `github_models_config` imports to the top of `github_service_security.py`.

## Constraints
No runtime behaviour change. Keep `gh`'s effective type: the base constructor takes `gh: Github` (what the removed overrides declared) and keeps `self._gh` typed `Any`.

## Acceptance Criteria
- No GitHub service subclass defines an `__init__` that only calls `super()`.
- `github_service_security.py` has one `github_models_config` import statement.
- mypy, `lint-imports` and GitHub tests pass.

## Testing Expectations
`uv run pytest tests/mcp_servers/github`. Then the full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Regenerate the generated reference if it lists the constructors.

## Out of Scope
Error mapping and search scoping.

## Dependencies
Do `srchqual001` first (same module).

## Unresolved Questions
If mypy reports new errors from the stricter type, fix them in these files or report them.

## AI Implementation Instruction
Re-verify each cited fact with `rg` or a test before editing. Keep the diff to the listed files and their tests. Behavior-preserving.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-210917
- **Related target files**: `scripts/mcp_servers/github/github_service_file.py`, `scripts/mcp_servers/github/github_service_issues.py`, `scripts/mcp_servers/github/github_service_pull_requests.py`, `scripts/mcp_servers/github/github_service_repository.py`, `scripts/mcp_servers/github/github_service_business.py`, `scripts/mcp_servers/github/github_service_security.py`
