# Use one authentication setup form in all MCP server entry modules

## Priority
Low

## Summary
The MCP server entry modules set up Bearer authentication in two different forms. Use the nested form everywhere.

## Background
Verification (2026-12-23, adversarial re-check): Corrected. The wrapper half of the original finding is refuted; the authentication-form half is confirmed.

- Refuted: "ten copies make every startup-policy change a ten-file edit". `plans/done/20261217-065940_mcpsrvrev001_consolidate-posture-gate-bodies.md` moved the gate rule into `shared.security.startup_flow.enforce_posture_gate`. It kept the ten zero-argument `_enforce_posture_gate()` wrappers on purpose (REQ-002, REQ-003: "A helper-only design that removes the per-module function is rejected"; UNK-02 records "Proceed with permanent wrappers"). `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` states the same design, including the name lookup by `MCPServer._enforce_startup_posture_gate()`. A gate policy change is a one-file edit.
- Confirmed: github, file read/write/delete, shell and mdq call `require_auth_token()` and `attach_auth_middleware()` as two statements; cicd, git, rag_pipeline and web_search nest the first call in the second.
- The nested form is the one to keep: `tests/mcp_servers/web_search/test_web_search_health.py::test_web_search_server_uses_the_shared_token` requires it for web_search, and it makes attaching an unchecked token impossible at that call site.

## Problem
Two forms exist for one security-relevant setup step. In the two-statement form nothing ties the checked token to the attached one, so a new server can copy the second line and drop the first. `tests/mcp_servers/test_require_auth_token.py` catches a missing call, not a mismatch.

## Reason for Change
Small consistency fix with no known behavior defect.

## Implementation Intent
Change the six two-statement modules to `attach_auth_middleware(app, require_auth_token(label, env_var, _cfg.auth_token))`. Keep each call at its current position in the module.

## Target Files or Areas
- `scripts/mcp_servers/github/github_server.py`
- `scripts/mcp_servers/shell/shell_server.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `scripts/mcp_servers/file/read_server.py`
- `scripts/mcp_servers/file/write_server.py`
- `scripts/mcp_servers/file/delete_server.py`

## Required Changes
- Nest the `require_auth_token()` call inside `attach_auth_middleware()` in the six modules.
- Keep label and environment variable strings unchanged.

## Constraints
- Keep the `_enforce_posture_gate()` wrappers and the gate position (decided by `mcpsrvrev001`).
- Do not move the auth setup relative to routes or exception handlers (mdq sets it up after its routes).
- Import of a server module with an empty token still raises `RuntimeError`.

## Acceptance Criteria
- All ten entry modules call `attach_auth_middleware(app, require_auth_token(...))`.
- `tests/mcp_servers/test_require_auth_token.py` and the server tests pass unchanged.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation names the two-statement form

## Out of Scope
- Posture gate wrappers and posture checks.
- Tool dispatch and audit code.

## Dependencies
- `plans/20261222-222521_mcpconv007_file-audit-single-boundary.md` and `plans/20261222-222837_mcpconv008_tool-annotation-helper.md` edit the file servers; implement this issue after them or rebase.

## Unresolved Questions
N/A: the wrapper question is already decided by `mcpsrvrev001`

## AI Implementation Instruction
Six two-line edits. Do not add a factory or a base-class helper.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004346
- **Related target files**: `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`
