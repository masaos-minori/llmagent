# Resolve the GitHub credential through typed config instead of a private import-time global

## Priority
Low

## Summary
`github_service_init` reads `GITHUB_TOKEN` at import time into a private global that `github_server` imports. Resolve it once through an explicit function or config value.

## Background
`Explicit in code`: `_GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")` is defined in `github/github_service_init.py`; `github_server` imports it and uses it in `_github_tool_availability`, `_github_capabilities` and `/health`. CI/CD resolves its credential through a dedicated policy function (`resolve_effective_credential`). Tests patch `github_server._GITHUB_TOKEN`.

Verification (2026-12-23, adversarial re-check): Confirmed. `github_server` imports `_GITHUB_TOKEN` and reads it at three places; no other production module does. The test patches of the private global are in `tests/mcp_servers/test_write_dangerous_audit.py` and `tests/mcp_servers/github/` (security compliance, server endpoints, write outcomes, health posture), and `github/test_service_init.py` asserts the import-time value. `deploy/`, `init.d/` and `tools/` do not read the name. CI/CD differs on purpose (environment with config fallback); this issue does not add a fallback for github.

## Problem
A private name crosses module boundaries, the value is fixed at first import, and `build_service(cfg)` is untyped and reads the global instead of taking the credential as input.

## Reason for Change
It couples health and availability to import order and makes tests patch module internals.

## Implementation Intent
Recommended option: add one public function next to `GitHubConfig` (or in `github_service_init.py`) that returns `os.environ.get("GITHUB_TOKEN", "")`, call it once in `github_server`, keep the result in a module variable there, and pass it to `build_service(cfg, token)`. Type `cfg` as `GitHubConfig`. The source stays the environment variable only.

## Target Files or Areas
- `scripts/mcp_servers/github/github_service_init.py`
- `scripts/mcp_servers/github/github_server.py`
- `tests/mcp_servers/github/`
- `tests/mcp_servers/test_write_dangerous_audit.py`

## Required Changes
- Add a public resolution point and remove the cross-module private import.
- Type `build_service`.
- Update tests that patch the private global.

## Constraints
- Keep the environment variable name and the `not_set` health behavior.
- Keep the no-retry client construction and its documented private timeout assignment.
- Never log the token.

## Acceptance Criteria
- No module imports a private name from `github_service_init`.
- `build_service` has annotated parameters and receives the credential as an argument.
- Health and tool availability behave as before with and without a token.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Changing authentication to the GitHub API.
- CI/CD credential handling.

## Dependencies
- `issues/20261223-004356_srvref011_merge-github-service-init.md`: do this issue first.
- `issues/20261223-004347_srvref002_server-key-config-literals.md` and `issues/20261223-004346_srvref001_server-startup-wiring.md` also edit `github_server.py`; do not run them in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not move the token into the config file; keep the source as the environment variable unless the owner decides otherwise.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004348
- **Related target files**: `scripts/mcp_servers/github/github_service_init.py`, `scripts/mcp_servers/github/github_server.py`, `tests/mcp_servers/github/`, `tests/mcp_servers/test_write_dangerous_audit.py`
