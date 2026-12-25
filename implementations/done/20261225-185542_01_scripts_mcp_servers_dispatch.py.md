## Goal
Remove the names `dispatch.py` keeps only for test imports.

## Scope
**Release unit**: reexports
- Modify: remove the two constant re-exports and `_write_tools`, adjust the re-export comment.

## Assumptions
N/A: none

## Design decisions
- `_is_side_effecting` returns `tool_name in ALL_SIDE_EFFECTING_TOOLS`, the same object the alias bound.

## Alternatives considered
N/A: single function-level refactor without contract impact.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
Modify: remove the two constant re-exports and `_write_tools`, adjust the re-export comment.
### Method
Edit in place; no behavior change.
### Details
`_is_side_effecting` returns `tool_name in ALL_SIDE_EFFECTING_TOOLS`, the same object the alias bound.

### Companion test files
- `tests/mcp_servers/test_mcp_dispatch.py`
  - Procedure: Modify: import the two constants from `mcp_servers.dedup_gate`.
  - Validation: `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`
- `tests/shared/test_http_transport.py`
  - Procedure: Modify: assert the transport set equals `ALL_SIDE_EFFECTING_TOOLS`.
  - Validation: `uv run pytest tests/shared/test_http_transport.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The alias and the constant are the same object; the gate tests in `test_mcp_dispatch.py` lock behavior.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/mcp_servers/test_mcp_dispatch.py tests/shared/test_http_transport.py -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n '_write_tools\b' scripts` finds nothing and `dispatch.py` imports neither idempotency cache constant. Both test modules pass and the side-effect set equality stays asserted.

## Out of Scope
`dispatch_tool()` structure, `DispatchResult` exports, the `_duplicate_cache`/`_idem_now`/`_idem_store` imports.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | — | — | |
| 2 | Add or update tests per Validation plan | Completed | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | |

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
- **Source issue**: issues/20261225-165155_dispcompat001_remove-dispatch-compat-reexports.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-185442_dispcompat001_remove-dispatch-compat-reexports.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-185542
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`, `tests/shared/test_http_transport.py`
