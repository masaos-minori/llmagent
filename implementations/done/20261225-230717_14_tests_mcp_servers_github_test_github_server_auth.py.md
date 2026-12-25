## Goal
- Replace this file's 3 byte-identical auth bodies with calls into the shared helper created by row 13 (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `REQ-002` purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

## Design decisions
- Keep the 3 test names and their class layout; the helper takes `(module, env var, token fixture)` constants from this file.

## Alternatives considered
N/A: the consolidation shape (delegate-to-helper) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tests/mcp_servers/github/test_github_server_auth.py`

### Procedure
- After `tests/mcp_servers/_server_auth_contract.py` exists (row 13), replace the bodies of `test_non_empty_token_imports`, `test_requests_require_the_token`, and `test_unset_variable_fails_fast` with helper calls passing this file's constants (`_MODULE = "mcp_servers.github.github_server"`, token env var `MCP_GITHUB_AUTH_TOKEN`)

### Method
- Body-only replacement; test names stay because docs cite the auth contract names.

### Details
- The 3 bodies are byte-identical across the auth pair (hash-verified 2026-12-25).

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations
N/A: test-only consolidation; no production behavior and no credential handling change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/github/test_github_server_auth.py -q` before and after: same collected count.

## Completion criteria
- All 3 auth contracts are asserted through the shared helper; no auth behavior change.

## Out of Scope
- The helper module itself (row 13's document); the counterpart driver file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-020754 | 20261226-020754 |  |
| 2 | Verify pinned test contracts unchanged (Validation plan) | Completed | 20261226-020754 | 20261226-020754 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-020920 | 20261226-020920 | full suite 2026-12-26: 20829 passed, 12 skipped; primary mypy Success (700 files); touched-slice mypy not increased vs HEAD (tests/shared 175=175, tests/mcp_servers 558<559, tests/agent 1080<1085); docs/tools gates Pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-002` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/mcp_servers/github/test_github_server_auth.py`
