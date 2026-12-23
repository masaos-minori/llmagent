## Goal
- Implement REQ-003 and REQ-004: one home for the target rule, details, and emission of the file servers.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/mcp_servers/file/common.py`.

## Assumptions
- The tool-annotation helper Plan edits `_annotate_tool` and `list_tools` of the same server files; the regions are separate.
- A cancelled call records `error`/`unexpected_error` (Plan UNK-01, recommendation applied); the documents extend the exactly-once guarantee to both file servers (UNK-02).

## Design decisions
- The mapping is file-specific, so it lives here and not in `scripts/mcp_servers/audit.py`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/mcp_servers/file/common.py`
### Procedure
- First write the companion test against the unchanged tree and run its characterization part.
- Then add the three functions below.
### Method
- `requested_target` (new): `(args: Mapping[str, object], keys: Sequence[str]) -> str`; return the first value among `keys` that is a non-empty `str`, else `""`.
- `call_tool_details` (new): `(target: str, roots: Sequence[str]) -> dict[str, str]` with `pre_condition` `""`, `post_condition` `""`, `requested_target` = `path_identifier(target, roots)` (also for an empty target).
- `emit_file_audit_event` (new): keyword-only `roots`, `session_id`, `request_id`, `action`, `target`, `outcome`, `error_code=""`, `idempotency_key=""`, `details=None`, `emission: AuditEmission | None = None`; returns `None`.
### Details
- Without `emission`, build `AuditEmission(audit_client(), ..., target_type="file")` from the identifiers.
- Call `emit(target=path_identifier(target, roots) if target else "", ...)`; catch `AuditUnavailableError` and call `count_and_report(str(exc), action)`.
- New imports: `AuditEmission`, `count_and_report`, `path_identifier` from `mcp_servers.audit`, `audit_client` from `mcp_servers.dispatch`, `AuditUnavailableError` from `audit_store.client`.

### Companion test files
- `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` (new)
  - Procedure: Create it first. For both servers, with `build_audit_fixture(service=...)` patched into `dispatch._audit_client` and a stand-in service (pattern of `tests/mcp_servers/file/test_file_server_audit_records.py`), assert every contract field except `event_id`, `occurred_at`, `service_instance_id` for: disabled `allowed_dirs`; `validate_args` failure; `ExecutionContextError` (an `x-execution-mode` header that disagrees); `FileAuthorizationError`; any other exception; success; and a handler raising `FileValidationError` (recorded `rejected`). Cover `source`/`destination` targets on the write server and an empty target. After the servers change, add: one `ast` test per server (one `_emit_audit_event` call in `call_tool`, inside `finalbody`); a patched `validate_args` raising `RuntimeError` gives one `error` record and propagates; a second `emit()` appends nothing; a refused append is counted and not raised; a non-string `path` records an empty target.
  - Validation: Characterization tests pass before any production edit and after; the added tests pass after seq 03 and 04.

## Compatibility considerations
N/A: no public interface change

## Security considerations
No new input. A non-string target yields an empty target instead of a `TypeError`; paths still enter only through `path_identifier()`.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/mcp_servers/file -q`
- `uv run lint-imports` and `uv run python tools/check_import_cycles.py` report no cycle.

## Completion criteria
- The three functions exist once; the read server still emits no record.

## Out of Scope
- `write_service.py`, `delete_service.py`, `audit.py`, `audit_store`, the event contract, and the read server.
- Changing any recorded value; a postcondition failure stays `rejected` as today.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Added requested_target, call_tool_details, and emit_file_audit_event with the new imports. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-111148 | 20261223-111148 | Companion test written first; 17 characterization tests green on the unchanged tree; guard-shape tests added after seq 03 and 04; whole file 27 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-111148 | 20261223-111148 | ruff and mypy clean except pre-existing tests/conftest.py:414; lint-imports 10 contracts kept; check_import_cycles reports only the pre-existing agent.workflow cycle; bandit clean. |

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
- **Requirement ID**: `REQ-003`, `REQ-004`
- **Source issue**: issues/20261222-100234_mcpconv007_file-audit-single-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222521_mcpconv007_file-audit-single-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092736
- **Related target files**: `scripts/mcp_servers/file/common.py`, `tests/mcp_servers/file/test_file_call_tool_audit_branches.py`
