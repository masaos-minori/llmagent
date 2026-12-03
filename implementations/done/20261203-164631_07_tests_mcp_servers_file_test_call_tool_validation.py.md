## Goal

Add direct-HTTP contract tests proving that unknown top-level and nested arguments are rejected for every
File Tool across the three file servers, and that a rejected call reaches neither dedup acquisition nor the
service handlers (REQ-005 direct-HTTP coverage, AC-3 rejection precedes dedup and handler execution).

## Scope
**Release unit**: N/A: not part of a release unit

- Test-only change in one file; the three servers are exercised through `TestClient`.

## Assumptions

- The module currently covers the disabled-tool gate and validator behavior
  (`tests/mcp_servers/file/test_call_tool_validation.py:3`); no wire-level unknown-field test exists in
  `tests/mcp_servers/file/` today.
- Auth headers come from `tests/mcp_servers/_auth_headers.py` (`MCP_TEST_AUTH_HEADERS`, used at
  `tests/mcp_servers/file/test_call_tool_validation.py:14`).
- The wire failure shape is the handler-level `CallToolResponse` with `is_error=True` and result
  `Validation error: {e}` (`scripts/mcp_servers/file/read_server.py:186`), not HTTP 422.
- AC-3 is asserted as "no dedup ledger row and no service-handler execution". A rejected call on the write
  and delete servers still emits the server-level `mcp_tool_exec` rejection record
  (`scripts/mcp_servers/file/write_server.py:180`); `scripts/mcp_servers/file/read_server.py` emits no audit record at all. The test
  must not assert that no `mcp_tool_exec` record exists.
- Cross-plan overlap: none.

## Design decisions

- Handler reachability is asserted with an `AsyncMock` patched over the dispatch entry point, following the
  existing pattern in `tests/mcp_servers/file/test_file_server_audit_records.py`.
- Dedup reachability is asserted through the isolated store seam, following
  `tests/mcp_servers/test_mcp_dispatch.py`, which already proves the durable-ledger refusal before the handler runs.

## Alternatives considered

- Asserting rejection through model construction only: rejected, that is what
  `tests/mcp_servers/file/test_file_schema_consistency.py` Group 2 already does and it does not prove the wire path.

## Implementation
### Target file
`tests/mcp_servers/file/test_call_tool_validation.py`

### Procedure

- Add one unknown-top-level-field case per File tool family (read, write, delete) driven through
  `POST /v1/call_tool` with the minimal valid arguments plus one extra key, so the rejection is attributable
  to the extra field alone.
- Add the nested case for `edit_file` (an unknown key inside an `operations` item) and one list-entry case
  for `read_multiple_files`.
- Add the ordering case: the rejected call produces no dedup ledger row and no service-handler execution.

### Method

- Keep every tool's minimal valid argument set in a module-level table so the new assertions read the same
  source as `tests/mcp_servers/file/test_file_schema_consistency.py` Group 2 and cannot drift.
- Assert the result text names the request model and the offending field, and that no value is echoed.

### Details

- Use the write and delete servers for the ordering case, since read tools are not side-effecting and do not
  take a dedup lease (`scripts/mcp_servers/dispatch.py:457`).
- Include one defaulted-argument case so the validated-dump hash behavior is pinned (Plan Risks).

## Compatibility considerations

- N/A: test-only. The existing disabled-gate tests stay green because the disabled check still runs before
  validation.

## Security considerations

- These tests are the proof that the documented `extra="forbid"` contract is actually enforced on the wire;
  keep the assertions fail-closed (assert rejection, not merely no crash).

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest -m "not repo_scan" tests/mcp_servers/file/test_call_tool_validation.py`, then
  `uv run pytest` for the full suite.
- `uv run ruff check`, `uv run mypy`

## Completion criteria

- Every File Tool has at least one passing direct-HTTP unknown-field assertion, including one nested case,
  and the ordering test shows no dedup row and no handler call for a rejected File write call.

## Out of Scope

- Registry unit tests (row 6); the docstring note correction (row 8).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add per-family wire-level unknown-field tests | Completed | 20261203-175650 | 20261203-180149 | Files: tests/mcp_servers/file/test_call_tool_validation.py |
| 2 | Add the nested `edit_file` operation-item case | Completed | 20261203-175650 | 20261203-180149 |  |
| 3 | Add the no-dedup-row and no-handler-execution ordering test | Completed | 20261203-175650 | 20261203-180149 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: tests/mcp_servers/file/test_call_tool_validation.py; no documentation row matched this procedure's scope; fast gates pass; end-of-batch full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-005` (direct-HTTP contract tests for every File Tool), `AC-3` (rejection before dedup and handler), `AC-5` (nested case coverage)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `tests/mcp_servers/file/test_call_tool_validation.py`
