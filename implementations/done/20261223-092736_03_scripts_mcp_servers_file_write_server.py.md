## Goal
- Implement REQ-001 and REQ-003 for the write server: one `AuditEmission` guard and one emission site.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/mcp_servers/file/write_server.py`.

## Assumptions
- The tool-annotation helper Plan edits `_annotate_tool` and `list_tools` of the same server files; the regions are separate.
- A cancelled call records `error`/`unexpected_error` (Plan UNK-01, recommendation applied); the documents extend the exactly-once guarantee to both file servers (UNK-02).
- The shared helpers of `scripts/mcp_servers/file/common.py` are in place (seq 02).

## Design decisions
- Copy the shape of `scripts/mcp_servers/git/git_server.py`: guard at entry, default `error`/`unexpected_error`, one `finally`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/mcp_servers/file/write_server.py`
### Procedure
- Keep `_emit_audit_event` with its current keyword signature plus an optional `emission` argument; its body delegates to `emit_file_audit_event` (new) with `roots=_cfg.allowed_dirs`.
- Delete `_requested_target` and `_emit_call_tool_audit`.
- Rewrite `call_tool` as below; remove imports that become unused.
### Method
- At entry: `session_id, request_id, idempotency_key = extract_request_context(request)`; build `AuditEmission(audit_client(), session_id=..., request_id=..., action=req.name, target_type="file", idempotency_key=...)`; set `outcome, error_code = "error", "unexpected_error"`.
- Wrap every branch, including the disabled-`allowed_dirs` check, in one `try`/`finally`. Branches only assign `outcome`/`error_code`: `rejected`+`tool_disabled`, `rejected`+`validation_error` (both validation paths), `rejected`+`authorization_error` (then re-raise), and from the result `rejected` or `ok` with empty `error_code`. Drop the `except Exception` branch: the default covers it.
- `finally`: `target = requested_target(req.args, ("path", "source", "destination"))[:80]` (new), then one `_emit_audit_event(...)` call with `details=call_tool_details(target, _cfg.allowed_dirs)` (new) and `emission=emission`.
### Details
- Read `req.args` in `finally`, after `validate_args()` may have replaced it, as today.
- Keep the existing comments that explain the disabled gate, and update the `call_tool` docstring.

## Compatibility considerations
N/A: no public interface change

## Security considerations
No new input. A non-string target yields an empty target instead of a `TypeError`; paths still enter only through `path_identifier()`.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/mcp_servers/file tests/mcp_servers/test_no_legacy_audit_files.py tests/mcp_servers/test_write_dangerous_audit.py -q` passes without edits to existing tests.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run python tools/check_import_cycles.py` report no new finding.
- Deploy hand-off (`skills/deploy/SKILL.md`) after the whole Plan lands.

## Completion criteria
- `call_tool` has exactly one `_emit_audit_event` call, inside `finally`.
- The characterization tests stay green.

## Out of Scope
- `write_service.py`, `delete_service.py`, `audit.py`, `audit_store`, the event contract, and the read server.
- Changing any recorded value; a postcondition failure stays `rejected` as today.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | call_tool rewritten as one AuditEmission guard at entry plus one emission in finally with default error/unexpected_error; _requested_target and _emit_call_tool_audit deleted; [:80] truncation kept; unused imports removed. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-111148 | 20261223-111148 | Guard-shape tests added to the companion test (seq 02); existing tests unchanged, including the kept keyword signature used by tests/mcp_servers/file/test_call_tool_validation.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-111148 | 20261223-111148 | Validation gates pass; targeted run 525 passed, 4 skipped; full filtered suite 20546 passed, 1 skipped; diff-cover pass. |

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
- **Requirement ID**: `REQ-001`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261222-100234_mcpconv007_file-audit-single-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222521_mcpconv007_file-audit-single-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092736
- **Related target files**: `scripts/mcp_servers/file/write_server.py`
