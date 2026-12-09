## Goal

Add the transport-boundary pin that an invalid `limit` reaching the rag-pipeline tool path returns a
structured error response (`is_error=True`, `error_code="validation_error"`) instead of a transport-level
500 (REQ-005 reject invalid count parameters).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`: one new pin in the call-tool audit
  class, mirroring `test_handler_error_emits_error_audit_record` (`:619-636`) for `rag_list_documents` with
  a `limit`-validation `ValueError`.
- Assert three things: HTTP `200`, `resp.json()["is_error"] is True`, and the audit record carries
  `outcome == "error"` with `error_code == "validation_error"`.
- No change to the existing pins, including `test_handler_error_emits_error_audit_record`.

## Assumptions
- Re-verification at HEAD `70d4833ce`: the mapping already exists in `scripts/mcp_servers/dispatch.py`
  (`:568-575` preview path, `:619-630` durable path), so this row adds the missing `limit`-path pin rather
  than a mapping fix (Plan REQ-005 correction and Blocker Log).
- The module already provides the fixtures the new pin needs: the `client` fixture (`:150-153`) builds a
  `TestClient` over `server.app` with the auth header, `fake_service._dispatch_table` replaces a handler,
  and `_capture_audit(monkeypatch)` / `_audit_records(...)` (`:135-147`) read the emitted audit rows.
- `rag_list_documents` is a dispatch-table entry
  (`scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:249` `fmt_list_documents`), so overriding that
  key with `AsyncMock(side_effect=ValueError(...))` exercises the same boundary as a real invalid `limit`.
- Frozen row 15 cites only "existing endpoint pattern" as evidence, so no stale line citation is inherited.

## Design decisions
- Drive the pin through `POST /v1/call_tool` with an `x-idempotency-key` header, exactly like the existing
  pins: the acceptance point AC-005 is the boundary response shape, which only the endpoint path produces.
- Assert `status_code == 200` explicitly: "not a 500" is the requirement, and without this assertion a
  future handler that raises `HTTPException` would still pass the `is_error` assertion.
- Name the raised error message with the argument (`"rag_list_documents: limit must be >= 1"`) so the pin
  also documents the message shape row 8 produces.

## Alternatives considered
- Call the real `fmt_list_documents()` with `limit=0` instead of a mock handler — rejected: the tool
  formatter rejects out-of-range values itself before reaching the manager, so the endpoint assertion would
  pin the formatter, not the boundary mapping (see the Plan's Blocker Log follow-up on that formatter path).
- Assert only the response body — rejected: the audit-record assertion is what proves the durable row is
  finalized as failed rather than left pending (`dispatch.py:621-630`).

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
### Procedure
- Add `test_invalid_limit_returns_structured_error` (new) next to `test_handler_error_emits_error_audit_record` in
  the same class, with the same `(client, fake_service, monkeypatch)` signature.
- Body: `_capture_audit(monkeypatch)`, set
  `fake_service._dispatch_table["rag_list_documents"] = AsyncMock(side_effect=ValueError("rag_list_documents: limit must be >= 1"))`,
  `POST /v1/call_tool` with `{"name": "rag_list_documents", "args": {"limit": 0}}` and a fresh
  `uuid.uuid4()` idempotency key, then assert `status_code == 200`, `is_error is True`, and one audit record
  with `outcome == "error"` and `error_code == "validation_error"`.
### Method
One test function; no new fixture or helper.
### Details
- `AsyncMock` is already imported in this module (used by the neighbouring pins).
- The assertion on a single audit record mirrors the existing pins' `len(records) == 1`.

## Compatibility considerations
- Test-only file; no production contract change.
- The pin constrains future edits: `error_type="validation_error"` at the boundary becomes a pinned contract.

## Security considerations
N/A: test-only change. The pin also guards that a validation message stays in a structured error response
rather than a generic transport error.

## Rollback considerations
N/A: revert the commit. No production change is paired with it, because the mapping already exists.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -k invalid_limit` | passes |
| Existing mapping pin | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py -k handler_error` | unchanged, green |
| Mutation check | temporarily raise `HTTPException(500)` instead of `ValueError` from `dispatch_tool`'s handler path locally, run the new pin, then revert | the pin fails |
| Endpoint suite | `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py` | no new failure |

## Completion criteria
- The module fails if a handler `ValueError` stops being mapped to `is_error=True` with
  `error_code="validation_error"` (AC-005).
- The pin asserts a non-500 transport status.
- Existing endpoint pins stay green.

## Out of Scope
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (row 10) and `scripts/mcp_servers/dispatch.py`
  (not a frozen row; read-only reference).
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` `fmt_list_documents()` `is_error` contract
  (Plan Blocker Log follow-up).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `rag_list_documents` invalid-`limit` endpoint pin | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |
| 2 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-011817 | 20261210-011817 | Closed 2026-12-10 in memo3 batch: Phase 2 landed; rows 9 and 10 verified with no edit (schema bounds and dispatch mapping already present); 1785 db+rag tests and 430 targeted tests passed; ruff/mypy(80 src)/importlinter/taxonomy clean |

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
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
