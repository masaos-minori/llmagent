# Load the shell server configuration once at startup

## Priority
Low

## Summary
shell-mcp reads its config file twice at import.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The only callers of `load_shell_policy()` are `scripts/mcp_servers/shell/shell_server.py:95` and `tests/mcp_servers/shell/test_shell_mcp_service.py::TestLoadShellPolicy`. `ConfigLoader.load` reads the file on each call.

## Problem
`Explicit in code`: `shell_server.py` does `_cfg = ShellConfig.load()` and then `_service = build_service(load_shell_policy())`, and `load_shell_policy()` in `shell_models.py` calls `ShellConfig.load()` again.

## Reason for Change
The posture and health views come from one load and the enforced policy from another, so they can describe different file contents, and the file is parsed twice.

## Implementation Intent
Add `build_shell_policy(cfg: ShellConfig) -> ShellPolicy` in `shell_models.py`, call it with the server's `_cfg`, and delete `load_shell_policy()`, which would have no production caller.

## Target Files or Areas
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/shell/shell_models.py`
- `tests/mcp_servers/shell/`

## Required Changes
- Add `build_shell_policy(cfg)` and use it in the server.
- Delete `load_shell_policy()` and move its test to the new function.

## Constraints
- Policy field values must be unchanged.
- A missing or invalid config still fails at import.

## Acceptance Criteria
- Startup loads `shell_mcp_server.toml` once while `shell_server` is imported.
- The resulting `ShellPolicy` equals the current one.
- No reference to `load_shell_policy` remains in `scripts/` or `tests/`.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Sandbox or allowlist behavior.

## Dependencies
- `issues/20261223-004347_srvref002_server-key-config-literals.md` and `issues/20261223-004346_srvref001_server-startup-wiring.md` also edit `shell_server.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change to the construction path only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004351
- **Related target files**: `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/shell/shell_models.py`, `tests/mcp_servers/shell/`
