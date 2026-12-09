## Goal
Drop the removed `audit_log_path` argument from the layer-consistency builders and close Phase 2 (`REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 2; the code rows 3 and 4 remove the field first. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.

## Design decisions
- Remove only what the removed field forces; assertions that do not name the field stay as they are.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`

### Procedure
1. Remove `audit_log_path=str(tmp_path / "audit.log"),` from the `ShellPolicy` and `ShellConfig` builders (line 108 at plan time).

### Method
- Both builders sit in this file; remove the argument from each.

### Details
- Last row of Phase 2: run the phase test run `uv run pytest tests/shared/protocols/test_shell_policy.py tests/mcp_servers/shell tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v` and `rg -n -i audit_log_path scripts/mcp_servers/shell scripts/shared/protocols config/shell_mcp_server.toml` (only the `reject_removed_keys` call in `shell_models.py` may remain).

## Compatibility considerations
The test stops constructing or reading a field that no longer exists.

## Security considerations
N/A: test-only edit.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v` after the phase's code rows land (row 12 names the phase run)
- `uv run ruff format --check tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` and `uv run ruff check tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`; `uv run mypy --no-namespace-packages tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` for a Python file
- `uv run pytest tests/shared/protocols/test_shell_policy.py tests/mcp_servers/shell tests/mcp_servers/cicd/test_tool_server_layer_consistency.py -v` (the phase run)

## Completion criteria
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` passes without `audit_log_path`.

## Out of Scope
Any other change to the test; production code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the test as described in Implementation > Procedure/Method/Details | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Requirement ID**: `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py`
