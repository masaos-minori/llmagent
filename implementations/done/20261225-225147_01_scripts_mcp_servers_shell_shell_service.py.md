## Goal
Delete _check_command and _resolve_cwd.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- `build_execution_plan` calls `check_argument_shape` directly.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/mcp_servers/shell/shell_service.py`
### Procedure
Delete _check_command and _resolve_cwd.
### Method
Direct edit.
### Details
REQ-001: Tests call `normalize_vector` with `check_argument_shape`, and `resolve_plan_cwd`; delete _check_command, _resolve_cwd, _validate_arg_shape.

### Companion test files
- `tests/mcp_servers/shell/test_shell_command_arg_contract.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_command_arg_contract.py -q`
- `tests/mcp_servers/shell/test_shell_mcp_service.py`
  - Procedure: Follow the change of the target; keep every assertion.
  - Validation: `uv run pytest tests/mcp_servers/shell/test_shell_mcp_service.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/shell -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Argument contracts and CWD rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-225247 | 20261225-225247 |  |
| 2 | Run the validation | Completed | 20261225-225247 | 20261225-225247 |  |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-210916_shellcheck001_remove-the-test-only.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223857_shellcheck001_remove-the-test-only.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-225147
- **Related target files**: `scripts/mcp_servers/shell/shell_service.py`, `tests/mcp_servers/shell/test_shell_command_arg_contract.py`, `tests/mcp_servers/shell/test_shell_mcp_service.py`
