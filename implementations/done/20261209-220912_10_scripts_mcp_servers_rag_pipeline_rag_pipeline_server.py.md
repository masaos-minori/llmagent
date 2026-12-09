## Goal

Confirm that a handler `ValueError` raised from the rag-pipeline tool path already becomes a structured
error response at the MCP boundary through `scripts/mcp_servers/dispatch.py`, and record that no
`rag_pipeline_server.py` edit is required; the boundary pin is row 15 (REQ-005 reject invalid count
parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- Verification of `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py:256-272` and `:313-319`: the
  server delegates to `dispatch_tool(...)` and propagates `r.outcome`/`r.error_type` into the
  `CallToolResponse`.
- Verification that `scripts/mcp_servers/dispatch.py:619-630` (and the preview-mode path at `:568-575`)
  already maps a handler `ValueError` to `is_error=True` with `error_type="validation_error"`.
- No edit expected in this file.

## Assumptions
- Re-verification at HEAD `70d4833ce` refutes the frozen row's premise ("Unhandled `ValueError` becomes a
  generic 500"): the mapping exists, which the Plan records in REQ-005 and in its Blocker Log
  (owner-approved residual-pin scoping).
- Frozen row 10 cites `rag_pipeline_server.py:165-172` and `:291-294`, and the Plan cites
  `dispatch.py:593-603`; at HEAD the corresponding sites are `_dispatch_rag_tool` at `:256-272`, the
  `/v1/call_tool` body at `:302-319`, and the `dispatch.py` mapping at `:619-630`. Frozen rows and Plan
  prose citations are not rewritten; the symbols are re-verified by name here.
- The equivalent handler-`ValueError` pin already exists at
  `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py:619-636`
  (`test_handler_error_emits_error_audit_record`); row 15 adds the `limit`-argument path.

## Design decisions
- The server keeps its own `RagPipelineServiceError` → `dispatch_error` mapping (`:265-272`) separate from
  the `ValueError` → `validation_error` mapping in `dispatch_tool`: one is a pipeline failure with a
  deliberately generic message, the other is an argument-validation failure whose message is safe to show.
- No `ValueError` handler is added in this file: duplicating the mapping would let the two layers disagree
  about `error_type`.

## Alternatives considered
- Catch `ValueError` in `_dispatch_rag_tool()` and build a `DispatchResult` here — rejected: it would shadow
  `dispatch_tool`'s mapping and its dedup/audit finalization branch at `dispatch.py:621-630`.
- Return a transport-level 500 — rejected: AC-005 requires a structured error response.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
### Procedure
- Read `:256-272` and `:313-319` and confirm `outcome`/`error_code` come from the `DispatchResult`, i.e. a
  `ValueError` from a handler surfaces as `error_code="validation_error"` with `is_error=True`.
- Make no change unless the mapping is found absent at implementation time, in which case record it in this
  document's Blocker Log before editing.
### Method
Verification row; no edit expected.
### Details
- The audit emission in the `finally` block (`:320-325`) is what row 15 asserts on, in addition to
  `is_error`.
- `_to_call_tool_response(r)` (`:319`) is the single place `DispatchResult` becomes a `CallToolResponse`.

## Compatibility considerations
N/A: no edit; the existing error-response shape is verified, not changed.

## Security considerations
N/A: the existing mapping is the mechanism that keeps validation messages structured; the pipeline-failure
message at `:270` remains deliberately generic because it can otherwise carry a URL or path.

## Rollback considerations
N/A: revert the commit (no change expected).

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Boundary pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -k handler_error` | existing pin green |
| New limit pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -k limit` | row 15's pin green |
| Endpoint suite | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | no new failure |

## Completion criteria
- An invalid `limit` reaching the tool path produces `is_error=True` with `error_type`/`error_code`
  `validation_error`, not a transport-level 500 (AC-005).
- The mapping is pinned by row 15 so removing it fails CI.
- `rag_pipeline_server.py` is unchanged.

## Out of Scope
- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` (row 15).
- `scripts/mcp_servers/dispatch.py` — the mapping lives there and is not a frozen row of this Plan.
- The `fmt_list_documents()` `is_error` contract (Plan Blocker Log follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Verify the dispatch boundary maps handler `ValueError` | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Confirm the row 15 `limit`-path pin passes | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Requirement ID**: REQ-005 (the MCP boundary returns a structured error response for invalid counts)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
