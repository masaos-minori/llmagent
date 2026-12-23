## Goal
The token checked is the token attached for file-delete-mcp (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/mcp_servers/file/delete_server.py`.
- Out of scope: Posture gate, tool dispatch, audit code.

## Assumptions
- The mcpconv007 and mcpconv008 Plans are completed, so the file servers are in their final shape for this change.
- No new test is added: the existing empty-token and server tests cover REQ-002 (Plan Tests section).

## Design decisions
- Nest `require_auth_token(...)` as the second argument of `attach_auth_middleware(...)` at the current position of the two statements.

## Alternatives considered
N/A: a helper or wrapper was rejected by the Issue and by an earlier consolidation decision.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_server.py`

### Procedure
Replace the two auth statements with the nested call.

### Method
Edit the file.

### Details
Replace
`require_auth_token("file-delete-mcp", "MCP_FILE_DELETE_AUTH_TOKEN", _cfg.auth_token)`
`attach_auth_middleware(app, _cfg.auth_token)`
with
`attach_auth_middleware(app, require_auth_token("file-delete-mcp", "MCP_FILE_DELETE_AUTH_TOKEN", _cfg.auth_token))` at the same position (format with `ruff format`). The `_enforce_posture_gate()` wrappers, routes and exception handlers are not touched; an empty token still makes the import raise `RuntimeError`.

## Compatibility considerations
Behavior is unchanged; the attached token is the checked token.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- AST scan of `scripts/mcp_servers/*/*_server.py`: every `attach_auth_middleware` call has a `require_auth_token` call as its second argument.
- `uv run pytest tests/mcp_servers tests/shared -q -p no:randomly -n logical`: pass with no test changed.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: nested form and unchanged behavior.

## Out of Scope
- Posture gate, tool dispatch, audit code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161015 | 20261223-161015 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-161015 | 20261223-161015 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161015 | 20261223-161015 | Implemented; tests pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-004346_srvref001_server-startup-wiring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024640_srvref001_server-startup-wiring.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160557
- **Related target files**: `scripts/mcp_servers/file/delete_server.py`
