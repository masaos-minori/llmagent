## Goal
- All ten MCP entry modules attach the Bearer middleware with the token that `require_auth_token` returns at the same call site.

## Priority
Low

## Scope
- **In-Scope**: Nesting `require_auth_token()` inside `attach_auth_middleware()` in the six two-statement entry modules.
- **Out-of-Scope**: Posture gate wrappers and position, posture checks, tool dispatch, audit code, and any factory or base-class helper.
- **Dependencies**: Runs after the mcpconv007 and mcpconv008 Plans, which edit the file servers. The srvref003 and srvref006 Plans edit other parts of the github and shell modules and are compatible; the srvref002 and srvref009 Issues are planned after this one.
  - **Depends on**: plans/20261222-222521_mcpconv007_file-audit-single-boundary.md | phase all | it edits `write_server.py` and `delete_server.py`
  - **Depends on**: plans/20261222-222837_mcpconv008_tool-annotation-helper.md | phase all | it edits the three file servers

## Background
Four entry modules nest the check inside the attach call; github, the three file servers, shell and mdq call the two functions as separate statements.

## Problem
In the two-statement form nothing ties the checked token to the attached one, so a new server can copy the second line and drop the first.

## Reason for Change
One form removes that gap for a security-relevant setup step. No behavior defect is known.

## Implementation Intent
Change six call sites to the nested form at their current positions.

## Requirements
- `REQ-001`: Each of the six modules calls `attach_auth_middleware(app, require_auth_token(label, env_var, _cfg.auth_token))` with its current label and environment variable strings.
- `REQ-002`: The call keeps its position relative to routes and exception handlers, the `_enforce_posture_gate()` wrappers are unchanged, and an empty token still makes the import raise `RuntimeError`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("github-mcp", "MCP_GITHUB_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/github/test_github_server_endpoints.py` | Verified |
| `scripts/mcp_servers/shell/shell_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("shell-mcp", "MCP_SHELL_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/shell/test_shell_server_auth.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("mdq-mcp", "MCP_MDQ_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/test_require_auth_token.py` | Verified |
| `scripts/mcp_servers/file/read_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("file-read-mcp", "MCP_FILE_READ_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/test_require_auth_token.py` | Verified |
| `scripts/mcp_servers/file/write_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("file-write-mcp", "MCP_FILE_WRITE_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/test_require_auth_token.py` | Verified |
| `scripts/mcp_servers/file/delete_server.py` | Modify: replace the two auth statements with the nested call. | It checks and attaches the token in two statements. | REQ-001, REQ-002 / AC-1, AC-2 | `require_auth_token("file-delete-mcp", "MCP_FILE_DELETE_AUTH_TOKEN", _cfg.auth_token)` followed by `attach_auth_middleware(app, _cfg.auth_token)` (checked in Step 2) | `tests/mcp_servers/test_require_auth_token.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/server.py` | `require_auth_token` returns the token it checked, and `attach_auth_middleware` takes it. | REQ-001 |
| `scripts/mcp_servers/web_search/web_search_server.py` | The nested form to keep. | REQ-001 |
| `tests/mcp_servers/test_require_auth_token.py` | Requires a `require_auth_token` call in every entry module; passes unchanged. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): An AST scan of `scripts/mcp_servers/*/*_server.py` finds ten `attach_auth_middleware` calls, each with a `require_auth_token` call as its second argument.
- `AC-2` (REQ-002): `uv run pytest tests/mcp_servers tests/shared` passes with no test changed.

## Tests
- `REQ-002`: the existing empty-token and server tests; the Issue asks for no new test.

## Documentation Impact
N/A: no document names the two-statement form.

## Assumptions
- Overlap judgment: the srvref003 and srvref005 Plans change the github module away from the auth statements, and the srvref006 Plan changes the shell service construction; all compatible.
- Overlap judgment: the mcpconv007 and mcpconv008 Plans edit the file servers elsewhere; sequencing dependency, as the Issue asks.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server.py` | Modify | Low | 14 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_server.py` | Modify | Low | 16 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | 13 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/read_server.py` | Modify | Low | 9 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/write_server.py` | Modify | Low | 11 | High (97% single author) | not applicable (rsynced) |
| `scripts/mcp_servers/file/delete_server.py` | Modify | Low | 12 | High (97% single author) | not applicable (rsynced) |

## Design
Path B by file count; no interface change. Decision: no helper is added, because the Issue forbids it and the wrapper question is closed by an earlier consolidation decision.

Plan-time AST scan (checked in Step 3): ten calls, six not nested, the six target modules. No symbol is removed or renamed, so no consumer scan is needed. Fallout check: each module shrinks by one line; `mdq_server.py` (24053 B) stays under the limit.

## Implementation steps
1. **Phase 1: Nest the calls**
   - [ ] Change `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py` (REQ-001, REQ-002).
2. **Phase 2: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/github/github_server.py` and the other five modules (REQ-001, REQ-002).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/github/github_server.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Entry modules | Static | AC-1 AST scan | No module without the nested form | 10 calls, 6 not nested |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The call moves and changes startup order. → **Mitigation**: Replace in place; the mdq call stays after its routes.
- **Risk**: A label or variable string is mistyped. → **Mitigation**: Strings are copied unchanged and the empty-token tests check the configured variables.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change six modules | Completed | — | 20261223-161015 |  |
| 2 | Run the checks | Completed | — | 20261223-161015 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-160557_1_scripts_mcp_servers_github_github_server.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-160557_2_scripts_mcp_servers_shell_shell_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160557_3_scripts_mcp_servers_mdq_mdq_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160557_4_scripts_mcp_servers_file_read_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160557_5_scripts_mcp_servers_file_write_server.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-160557_6_scripts_mcp_servers_file_delete_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004346_srvref001_server-startup-wiring.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024640
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/github/github_server.py` | 1, 2 | AC-1, AC-2 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/github/github_server.py` | 1, 2 | AC-1, AC-2 | `tests/mcp_servers/github/test_github_server_endpoints.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_server_auth.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/shell/shell_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/shell/test_shell_server_auth.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/mdq/mdq_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/file/read_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/file/read_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/file/write_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/file/write_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Explicit in issue |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/file/delete_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Confirmed by repository evidence |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/file/delete_server.py` | 1 | AC-1, AC-2 | `tests/mcp_servers/test_require_auth_token.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-160557 -->
