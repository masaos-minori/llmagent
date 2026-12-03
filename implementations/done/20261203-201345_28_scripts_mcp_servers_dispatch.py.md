## Goal

Map the new outcome field in `_to_call_tool_response` so the File delete success path carries it to `CallToolResponse`, per `REQ-001` (closed-vocabulary outcome on the MCP response); added by amendment 2026-12-03 (user-approved scope change).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The File delete success path builds the control response only through this fixed field mapping (`scripts/mcp_servers/file/delete_server.py:265`); without the change the outcome is dropped.
- Carrier decision (user-confirmed 2026-12-03): the handler contract accepts either a plain `str` (existing tools, no outcome) or a text-plus-outcome pair formed by the delete handler wrapper (document 06); `dispatch_tool` normalizes the pair and attaches the outcome to `DispatchResult` (document 26).

## Design decisions

- Mapping-only change to the fixed field list in `_to_call_tool_response` (lines 231-239): add `write_outcome` from `DispatchResult`.
- Normalization is backward compatible: a plain `str` handler return keeps the empty-default outcome; no existing tool handler changes.
- The server-side declared-policy retryability decision at line 123 is unchanged (Plan Design): no-auto-retry enforcement is an Agent decision, not a server response field.

## Alternatives considered

- Parsing the outcome from handler display text in `dispatch_tool`: rejected per REQ-005 (no text-parsing control flow).
- Keeping the handler contract as plain `str` and bypassing `_to_call_tool_response` on the delete success path: rejected — the success path exits through this mapping at `delete_server.py:265`, and bypassing it would fork the response construction.

## Compatibility considerations

- Handlers returning plain `str` keep current behavior with the empty default (AC-4).

## Security considerations

- N/A: mapping and normalization only; no new trust boundary.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`

### Procedure

- In `dispatch_tool`, normalize the handler return value: accept `str` (no outcome) or a text-plus-outcome pair, and set the outcome on the constructed `DispatchResult`.
- Add `write_outcome` to the fixed field list in `_to_call_tool_response` (lines 231-239), mapped from `DispatchResult`.

### Method

- Keep the existing dispatch flow and declared-policy behavior at line 123 unchanged; the pair normalization must not alter dedup or audit behavior.

### Details

- Verified sites: `_to_call_tool_response` lines 231-239 (fixed field list, no outcome today); `dispatch_tool` builds `DispatchResult` from the handler text only.
- Verification correction (2026-12-03 recheck): the handler return is consumed at three sites, so the pair normalization must cover all of them — `_dispatch_with_heartbeat` (lines 213-228, annotated `-> str`, returns at 223 and 226), the preview branch (line 437), and the applied branch (lines 474, 517-537). In the applied branch the value passed to `_finalize_dedup` (line 517) must stay the text, while the constructed `DispatchResult` (lines 526-532) carries the outcome; the degraded-path overlay cache (`_idem_store`, line 537) stores the whole `DispatchResult`, so a replayed result keeps the outcome only if the field is set on it.

## Validation plan

- Mapping assertions (populated and empty-default cases): `uv run pytest tests/mcp_servers/test_mcp_dispatch.py` (standalone test row, document 27; AC-1, AC-4).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- A `DispatchResult` carrying an outcome produces a `CallToolResponse` with the same value; plain-`str` handlers keep the empty default; existing dispatch tests pass.

## Out of Scope

- The `DispatchResult` field itself (document 26); the delete handler wrapper (document 06); server-side retryability behavior (unchanged).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-212019 | 20261203-212019 | Recheck 2026-12-03: normalize the pair at handler sites 223/226, 437, 517-537 |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 27 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/dispatch.py`, `tests/mcp_servers/test_mcp_dispatch.py`
