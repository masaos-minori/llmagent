## Goal

Populate `CallToolResponse.write_outcome` from the structured service outcome on the File delete server, per `REQ-001` (closed-vocabulary outcome on the MCP response) and `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Success path: `call_tool` returns `mcp_servers/dispatch.py`'s `_to_call_tool_response` (line 265), so the mapping in document 28 and the `DispatchResult` field in document 26 must exist before the field is populated end to end.

## Design decisions

- Carrier decision (user-confirmed 2026-12-03): the dispatch handler contract accepts plain `str` or a text-plus-outcome pair normalized by `dispatch_tool` (document 28); the pair is formed in the service handlers in `scripts/mcp_servers/file/delete_service.py` (document 05, `fmt_delete_file` / `fmt_delete_directory` + `get_dispatch_table` annotation), so this file needs no code change. Recorded here as an amendment: this procedure is a no-op.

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

- No code change: the pair is formed in the service handlers (document 05), so the outcome reaches the control response through `dispatch_tool` normalization (document 28) and the `DispatchResult` field (document 26). Amendment recorded 2026-12-03 after the carrier decision; this procedure executes as a no-op verification of the existing exit path.
- Leave the pre-dispatch error-branch responses unchanged (no classified outcome).

### Method
- Verified sites: `call_tool` (lines 223-265); success path exits through `_to_call_tool_response` at line 265; audit logging (`_emit_call_tool_audit`) is unchanged.

### Details

- The audit `outcome` label (`ok`/`rejected` at line 262) is the server audit value, not the write outcome; do not conflate them.
- Verification correction (2026-12-03 recheck): the lines 223-265 and the `_to_call_tool_response` exit at line 265 match the current source. As written, the pair cannot be formed in this file: `call_tool` only sees the `DispatchResult` produced by `dispatch_tool` from the table entry, and the table handlers return text only. The structured response is visible only inside the service handler (document 05). Either the pair is formed there and this file stays unchanged, or this file would have to call the service methods directly and duplicate handler logic. Decision pending before implementation.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214202 | 20261203-214202 | No-op amendment: pair formed in document 05, so no change in delete_server.py; exit path verified through dispatch_tool |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 14 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 | No-code-change verification; gates pass on the batch changed-file set |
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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response), `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/file/delete_server.py`
