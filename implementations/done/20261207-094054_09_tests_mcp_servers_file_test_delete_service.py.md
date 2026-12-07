## Goal
Drop the removed `audit_log_path` constructor argument, the vestigial OS-error test and the default-path assertion from the delete service tests (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`tests/mcp_servers/file/test_delete_service.py` only.

## Assumptions
- Phase 2 rows apply in sequence: the contract, the delete service, the delete server and the write service first, then the test rows, so the file-server tests are run after the code rows are applied.
- `test_write_audit_log_handles_os_error` exercises no production code: it patches `_write_audit_log` and opens a file path inside the test, so deleting it loses no coverage; `TestAuditLog` keeps the client-append tests.

## Design decisions
- Delete the vestigial test and the default-path assertion; do not replace them, because the behavior they described (a dedicated audit file) no longer exists.
- Change the constructor calls only by removing the argument.

## Alternatives considered
N/A: nothing to substitute for tests of a removed file path.

## Implementation
### Target file
`tests/mcp_servers/file/test_delete_service.py`
### Procedure
1. Remove the `audit_log_path=` keyword from the `DeleteFileService(...)` construction in the `service` fixture and in the root-file test that builds its own service.
2. Delete `TestAuditLog.test_write_audit_log_handles_os_error`.
3. In `test_build_service_with_allowed_dirs`, delete the assertion on `svc._audit_log_path`.
4. Run ruff and remove imports left unused by the deletion (`time` and `patch` only if no other test needs them).

### Method
Test edits only.

### Details
- The refused-append test (`test_refused_append_is_counted_and_not_propagated`) and the record tests stay and prove the append goes through the client.
- The fixture returns `(svc, tmp_path)`; its shape does not change.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit together with the code rows.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on `tests/mcp_servers/file/test_delete_service.py`.
- `uv run pytest tests/mcp_servers/file/test_delete_service.py -q` with at least one collected test, after the code rows are applied.
- `rg -n "audit_log_path|_audit_log_path|delete_audit" tests/mcp_servers/file/test_delete_service.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module constructs the service without an audit path and has no reference to the removed field (REQ-003).
- The module passes against the Phase 2 code rows (REQ-003).

## Out of Scope
- `DeleteFileService` production code (its own row).
- The client-append and counter tests, which stay as they are.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-103621 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). All 4 steps applied; import time removed (no remaining use), patch kept. No procedure correction needed. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-103621 | This row is itself the test row. pytest tests/mcp_servers/file/test_delete_service.py: 51 passed after the code row was applied. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-103621 | ruff format/check pass. mypy: 11 findings, all pre-existing in the unchanged part of the file (14 on the HEAD copy); tests are outside the gate mypy scope (scripts/ tests/eventbus tools). rg for the audit-path patterns: no match (completion criteria met). Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A. |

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
- **Requirement ID**: REQ-003 (delete service tests follow the removed audit path parameter)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `tests/mcp_servers/file/test_delete_service.py`
