# Make the github package import lazy like the other MCP server packages

## Priority
Medium

## Summary
`mcp_servers/github/__init__.py` still imports `github_server` eagerly, so importing any github submodule runs the server module.

## Background
`Explicit in code`: the file does `from . import github_server as server`. The other server packages expose the alias through `__getattr__`. `Confirmed by execution`: importing only `mcp_servers.github.github_models` left `mcp_servers.github.github_server` in `sys.modules`.

Verification (2026-12-23, adversarial re-check): Confirmed, and stronger than filed. Executing `import mcp_servers.github.github_models` without `MCP_GITHUB_AUTH_TOKEN` fails with `ValueError`: the traceback runs `github/__init__.py` -> `github_server.py` -> `GitHubConfig.load()`. So importing a model module needs the server's secret. `plans/done/20261023-115449_plan.md` made the other packages lazy and recorded the assumption "`github/__init__.py` imports nothing", which is false for the current source, so this is a missed item and not a decision. No caller of `mcp_servers.github.server` was found in `scripts/`, `tests/` or `deploy/`. Production binaries import the module once; the double execution affects `python -m` only. Priority raised to Medium (testability).

## Problem
Importing a github model or tool module loads the server config, builds the service and computes the posture. `Strongly implied by code`: under `python -m mcp_servers.github.github_server` the module body runs twice. `tests/mcp_servers/test_config_isolation_import.py::test_a_server_module_executes_once_under_python_m` counts `importlib.import_module` calls and so cannot see a re-import made by a `from . import` statement, and its lazy-alias cases omit github.

## Reason for Change
The earlier change that made package imports side-effect free did not cover this package.

## Implementation Intent
Use the same lazy `__getattr__` alias as `mcp_servers/git/__init__.py` and extend the tests to github.

## Target Files or Areas
- `scripts/mcp_servers/github/__init__.py`
- `tests/mcp_servers/test_config_isolation_import.py`

## Required Changes
- Replace the eager import with a lazy `server` alias.
- Add `("github", "server", "github_server")` to the lazy-alias test cases.
- Make the single-execution test see statement imports, for example by asserting that importing the entry module's parent package does not put the target module in `sys.modules`.

## Constraints
- `from mcp_servers.github import server` must keep working.

## Acceptance Criteria
- Importing `mcp_servers.github.github_models` does not import `github_server`.
- `python -m mcp_servers.github.github_server` executes the module once.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Other packages' `__init__.py` files.

## Dependencies
- `issues/20261223-004350_srvref005_github-stale-docstrings.md` edits the same `__init__.py`; either order works, not in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Copy the existing lazy-alias form; do not introduce a shared helper for it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004349
- **Related target files**: `scripts/mcp_servers/github/__init__.py`, `tests/mcp_servers/test_config_isolation_import.py`
