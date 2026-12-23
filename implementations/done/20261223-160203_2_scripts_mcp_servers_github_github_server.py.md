## Goal
`github_server` resolves the token once, keeps it in its own variable, and imports no private name (REQ-003, REQ-004).

## Scope
**Release unit**: token-resolution
- In scope: `scripts/mcp_servers/github/github_server.py`.
- Out of scope: Health, capability, and availability logic.

## Assumptions
- The token source stays the `GITHUB_TOKEN` environment variable only (owner-level choice (a) of the Plan, adopted under the owner's standing instruction; not an individually given approval).
- The server module keeps the variable name `_GITHUB_TOKEN`, so the server tests' patches of the server's own variable stay valid and only the factory test changes.

## Design decisions
- One public resolution function; the token is a function argument, never a `GitHubConfig` field, so it never enters a config view or repr.

## Alternatives considered
N/A: the Plan Design recorded options (b) and (c) and why (a) was chosen.

## Implementation
### Target file
`scripts/mcp_servers/github/github_server.py`

### Procedure
Change the import and the service construction.

### Method
Edit the file.

### Details
- `from mcp_servers.github.github_service_init import build_service, resolve_github_token`.
- Before the service construction add `_GITHUB_TOKEN = resolve_github_token()` (module variable, same name as before) and call `_service: GitHubService = build_service(_cfg, _GITHUB_TOKEN)`.
- The three `if not _GITHUB_TOKEN:` gates are unchanged.

## Compatibility considerations
Tests that patch `github_server._GITHUB_TOKEN` keep working.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github tests/mcp_servers/test_write_dangerous_audit.py -q -p no:randomly -n logical`: pass.
- `uv run python tools/check_module_size.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-3`: no private import from the factory module and behavior is unchanged with and without a token.

## Out of Scope
- Health, capability, and availability logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-160345 | 20261223-160345 | Implemented; tests pass |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/20261223-004348_srvref003_github-token-import-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024539_srvref003_github-token-import-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160203
- **Related target files**: `scripts/mcp_servers/github/github_server.py`
