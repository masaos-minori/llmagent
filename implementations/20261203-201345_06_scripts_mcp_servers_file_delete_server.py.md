## Goal

Populate `CallToolResponse.write_outcome` from the structured service outcome on the File delete server, per `REQ-001` (closed-vocabulary outcome on the MCP response) and `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Success path: `call_tool` returns `mcp_servers/dispatch.py`'s `_to_call_tool_response` (line 265), so the mapping in document 28 and the `DispatchResult` field in document 26 must exist before the field is populated end to end.

## Design decisions

- Carrier decision (user-confirmed 2026-12-03): the dispatch-table handler returns a text-plus-outcome pair; `dispatch_tool` normalizes it (document 28) and attaches the outcome to `DispatchResult` (document 26). This document wires the delete handlers to form the pair from the structured service response.

## Alternatives considered

- Filling the response from display text on the server side: rejected — no text parsing for control flow (REQ-005).

## Compatibility considerations

- Pre-dispatch error branches (lines 240-252) construct `CallToolResponse` directly; they keep the empty default outcome (AC-4).

## Security considerations

- N/A: wiring change only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_server.py`

### Procedure

- Wrap the delete dispatch-table handlers so they return the formatter text plus the structured `write_outcome` from the service response (documents 04 and 05).
- Leave the pre-dispatch error-branch responses unchanged (no classified outcome).

### Method
- Verified sites: `call_tool` (lines 223-265); success path exits through `_to_call_tool_response` at line 265; audit logging (`_emit_call_tool_audit`) is unchanged.

### Details

- The audit `outcome` label (`ok`/`rejected` at line 262) is the server audit value, not the write outcome; do not conflate them.

## Validation plan

- End-to-end response for file and directory delete: `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py` (standalone test row, document 14).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- For an applied call whose completion audit failed, the control response carries the structured outcome via the dispatch mapping; error-branch responses keep the empty default.

## Out of Scope

- The `DispatchResult` field (document 26) and the response mapping in `scripts/mcp_servers/dispatch.py` (document 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | Pins live in document 14 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs row covered by document 22 |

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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response), `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/file/delete_server.py`
