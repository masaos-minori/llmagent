## Goal

Add the test that proves the approved best-effort policy: a failing dedicated write-audit write is logged, not propagated, and the applied write stays applied (REQ-005, policy test gap).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The existing audit tests (`test_successful_write_emits_audit_record_with_before_after_and_user`, `test_edit_emits_audit_record`, lines 824-842) prove record content only; this row adds the failure-behavior test alongside them in the same test class.

## Design decisions

- Assert only the service-level invariant from the policy: the failure is logged, no exception propagates, and the result stays `applied=True`; do not assert transport retry behavior (Plan risk mitigation).
- Trigger the failure with an injected `OSError` (unwritable audit path), keeping the write path itself functional.

## Alternatives considered

- N/A: the test is the deliverable.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_write_mcp_service.py`

### Procedure
- Add `test_audit_write_failure_is_logged_and_not_propagated` (new) to the class containing the existing audit tests.

### Method
- Construct the service with an audit path that raises `OSError` on open (e.g. a path under a non-directory or a patched `open`), perform a write that succeeds, and assert:
  - `result.applied is True` and no exception propagates from `_write_audit_log` (`scripts/mcp_servers/file/write_service.py:134-149`);
  - the failure is logged (caplog `logger.error`, matching line 149).

### Details

- Keep the test deterministic: no sleeps, no reliance on real `/opt/llm/logs`; use `tmp_path` for the target file and an unwritable audit path.

## Compatibility considerations

- N/A: test-only addition; existing tests unchanged.

## Security considerations

- N/A: test code only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py` — new test passes; audit failure does not propagate; applied write stays applied (AC-5).
- Run `tests/mcp_servers/file/test_file_server_audit_records.py` and `tests/mcp_servers/file/test_delete_service.py::test_write_audit_log_creates_file_and_appends` to confirm no regression.
- `uv run python tools/run_validation_gates.py` for this file.

## Completion criteria

- The new test proves the approved policy and passes; the invariant "an audit failure never turns an applied write into a retryable failure" is locked by regression coverage (AC-5).

## Out of Scope

- Delete-side intent-phase behavior (already covered by `test_delete_service.py`); transport-layer retry classification.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the audit-failure test per Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-005` (test proving the approved best-effort policy)
- **Source issue**: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-162547_filemcp005_audit-docs-write-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-223117
- **Related target files**: `tests/mcp_servers/file/test_file_write_mcp_service.py`
