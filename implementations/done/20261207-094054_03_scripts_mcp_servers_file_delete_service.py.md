## Goal
Remove the delete audit path constant, the unread constructor parameter and field, and the `server.audit_log_writable` block from the file-delete service (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`scripts/mcp_servers/file/delete_service.py` only: `AUDIT_LOG_PATH`, `DeleteFileService.__init__`, `build_service()` and `validate_file_delete_security()`. The audit append through the client (`DeleteFileService._write_audit_log`) is unchanged.

## Assumptions
- `_audit_log_path` is assigned in `DeleteFileService.__init__` and read nowhere in `scripts/` (Plan Step 3), so removing it changes no behavior; the tests that read it are edited in their own rows.
- The Frozen intent-before-dispatch Plan (id `auditsql004`) also lists this file; its edits already landed in commit `e1f441e42`. Re-read the file before editing and keep them (compatible overlap, recorded in the Plan).
- Removing the check changes the posture fingerprint of file-delete-mcp once, because its fingerprint view loses a key (see the server row); tests assert only the fingerprint format.

## Design decisions
- Remove the parameter from `validate_file_delete_security()` rather than keep an ignored argument: the function becomes `validate_file_delete_security(cfg)`, and no caller needs the old second argument after the server and test rows are applied.
- Remove imports only if they become unused (`REASON_DEPENDENCY_UNREACHABLE`); `os` and `REASON_NOT_APPLICABLE` keep other uses.

## Alternatives considered
Re-scoping the check to the audit store was rejected: the store is reached through the client with no client-visible path (ADR-018 INV-02), so there is nothing for a client posture check to inspect.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_service.py`
### Procedure
1. Re-read the file, then delete the `AUDIT_LOG_PATH` constant and the two comment lines above it.
2. In `DeleteFileService.__init__`, drop the `audit_log_path` parameter and the `_audit_log_path` assignment, and update the docstring.
3. In `build_service()`, drop the `audit_log_path=AUDIT_LOG_PATH` argument.
4. In `validate_file_delete_security()`, drop the `audit_log_path` parameter, delete the whole `audit_status` block (the `if not audit_log_path:` chain and the `SecurityCheckResult` appended for `server.audit_log_writable`), and remove the sentences of the docstring that describe audit-log writability.
5. Run `uv run ruff check` and remove any import that became unused.

### Method
Deletion only. The function keeps returning the base checks followed by `server.allowed_root_protected`, in the order the contract expects.

### Details
- The constant is defined with a two-line comment saying the path was removed from the config layer; both go with it.
- The check block spans from `if not audit_log_path:` to the append of `server.audit_log_writable`, ending just before `return checks`.
- The module docstring comment `log path is owned by file_delete_mcp_server.py` refers to the application log and stays.
- Correction (adversarial verification): the module docstring line 8 also claims the entry point reports "its audit-log dependency", which is the check being removed here, so that phrase is reworded as part of this row. The `REASON_DEPENDENCY_UNREACHABLE` import becomes unused after the block deletion and is removed (confirmed: no other use in this module). `os` keeps its `os.walk` use at line 215, so it stays.

## Compatibility considerations
The `file_delete` health check list loses `server.audit_log_writable` (the contract row is removed by the contract row of this Plan). `build_service()` and `DeleteFileService` lose the `audit_log_path` argument, so any caller passing it must be edited; the file-server tests do and are Plan rows.

## Security considerations
N/A: a posture check for a retired file is removed; the intent and completion records still go through the client and the fail-closed intent behavior is unchanged.

## Rollback considerations
N/A: revert the commit; the service, server and tests change together, so revert them as one set.

## Validation plan
- `uv run ruff format` and `uv run ruff check` on `scripts/mcp_servers/file/delete_service.py`, `uv run mypy scripts/mcp_servers/file/delete_service.py`, `uv run bandit scripts/mcp_servers/file/delete_service.py`.
- After the server row and the test rows are applied: `uv run pytest tests/mcp_servers/file -q` and `uv run pytest tests/shared/test_security_posture_contract.py -q`.
- `rg -n "AUDIT_LOG_PATH|audit_log_path|audit_log_writable" scripts/mcp_servers/file/delete_service.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The service defines no audit path constant, parameter or field and no `server.audit_log_writable` check (REQ-003).
- `validate_file_delete_security()` returns the base checks plus `server.allowed_root_protected` and nothing else (REQ-003).

## Out of Scope
- `scripts/mcp_servers/file/delete_server.py`, the contract and the tests (their own rows).
- `DeleteFileService._write_audit_log` and the intent and completion records.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-101954 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing: the constant and its two comment lines, the param and field in __init__, the audit check block, and the unused import. Correction applied to procedure Details: module docstring also claimed the audit-log dependency check, reworded. File re-read first: auditsql004 edits (commit e1f441e42) present and kept (intent-before-dispatch record path in _write_audit_log). Applied all 5 steps; REASON_DEPENDENCY_UNREACHABLE import removed (no other use), os and REASON_NOT_APPLICABLE kept. Note wording correction only: line-number and pipe-separated patterns removed from the Notes cell (the workitem table requires six cells and the stale-reference checker reads numbers in notes as document citations). Substance unchanged. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-110128 | No test edits in this row (test rows 07-10 own them). Interim state recorded: tests/mcp_servers/file/test_file_security_validation.py and test_file_security_validation/test_file_delete_health_posture.py now fail to import AUDIT_LOG_PATH, and scripts/mcp_servers/file/delete_server.py:113 still passes audit_log_path; both are resolved by rows 04 and 07-10. Re-run tests/mcp_servers/file at end of batch. End-of-batch full suite found one caller outside the Plan rows: tests/mcp_servers/cicd/test_tool_server_layer_consistency.py::_file_delete_dispatch still passed audit_log_path and failed with TypeError. It was edited to construct DeleteFileService(allowed_dirs=[tmp_path]) and 62 tests pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-101954 | ruff format/check, mypy, bandit pass on the file. rg for the three audit-path patterns in the file: no match (completion criteria met). validate_file_delete_security(cfg) now returns base checks + server.allowed_root_protected only. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A: docs/00_index.md maps the file-server audit-path wording to Plan rows 13-19, not to this code row. Full suite + diff-cover deferred to end of plan batch. |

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
- **Requirement ID**: REQ-003 (retire the unread delete audit path and its posture check)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `scripts/mcp_servers/file/delete_service.py`
