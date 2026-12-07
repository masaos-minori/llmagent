## Goal
Remove the delete-side audit-path cases from the file security validation tests and make the delete helper call the validator with the config only (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`tests/mcp_servers/file/test_file_security_validation.py` only.

## Assumptions
- Phase 2 rows apply in sequence: the contract, the delete service, the delete server and the write service first, then the test rows, so the file-server tests are run after the code rows are applied.
- `test_ids_match_the_frozen_contract` reads `REQUIRED_CHECK_IDS["file_delete"]`, so it follows the contract row and needs no edit beyond the constants it compares.

## Design decisions
- Delete the whole `TestAuditLogWritable` class: every case in it exercises the removed check.
- Keep one assertion that the delete result set does not contain `server.audit_log_writable`, so the removal is guarded.

## Alternatives considered
N/A: the cases test behavior that no longer exists.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_security_validation.py`
### Procedure
1. Remove `server.audit_log_writable` from `DELETE_CHECK_IDS` and the `AUDIT_LOG_PATH` import.
2. Change `_delete_results()` to take `allowed_dirs` only and call `validate_file_delete_security(cfg)`.
3. Delete the `TestAuditLogWritable` class.
4. In `TestFileDeleteCheckSet`, remove the `audit_log_path=` argument and the `AUDIT_LOG_PATH not in result.message` assertion from `test_no_message_names_a_configured_path`, and add an assertion that `server.audit_log_writable` is not a produced check id.
5. Run ruff and remove imports that became unused (`os`, `REASON_DEPENDENCY_UNREACHABLE` and similar, only if no other test uses them).

### Method
Test edits only; no production change.

### Details
- The helper is `_delete_results`; other test classes in the module call it with a positional `allowed_dirs` tuple, which stays valid.
- `REASON_NOT_APPLICABLE` and `SecurityCheckStatus` are used by the allowed-root cases and stay imported.
- Correction (adversarial verification): `test_no_message_names_a_configured_path` is in `TestFileDeleteMessages`, not in `TestFileDeleteCheckSet`; the negative assertion is added to `test_never_raises_for_a_policy_violation` in `TestFileDeleteCheckSet`, and that test also passed `audit_log_path="/"`, which is removed here. `REASON_DEPENDENCY_UNREACHABLE` stays imported (used by the write-writability test outside the deleted class); `os` stays imported (used by `monkeypatch.setattr(os, "access", ...)` in the write tests).
- Correction: the module docstring says `validate_file_delete_security()` adds "root protection and the audit-log dependency" and that "no ... audit log path is echoed", both stale after this row; reworded.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit together with the code rows.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on `tests/mcp_servers/file/test_file_security_validation.py`.
- `uv run pytest tests/mcp_servers/file/test_file_security_validation.py -q` with at least one collected test, after the code rows are applied.
- `rg -n "audit_log_writable|AUDIT_LOG_PATH|audit_log_path" tests/mcp_servers/file/test_file_security_validation.py` matches only the new negative assertion.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The module has no audit-path case, no `audit_log_path` argument and no `AUDIT_LOG_PATH` import (REQ-003).
- The delete check set equals the contract tuple and the module passes (REQ-003).

## Out of Scope
- The read and write validator tests of the same module.
- The production validator and the contract (their own rows).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-103431 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Corrections recorded in Details: the named test is in TestFileDeleteMessages, not TestFileDeleteCheckSet, and test_never_raises_for_a_policy_violation also carried an audit_log_path argument (removed). Module docstring stale claim about the audit-log dependency reworded. All steps applied; AUDIT_LOG_PATH import removed (os and REASON_DEPENDENCY_UNREACHABLE kept, still used by the write tests). |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-103513 | This row is itself the test row. pytest tests/mcp_servers/file/test_file_security_validation.py: 44 passed after the code rows were applied (TestAuditLogWritable removed, negative assertion added). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-103513 | ruff format/check and mypy pass on the file. rg matches only the new negative assertion. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A. |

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
- **Requirement ID**: REQ-003 (file security validation tests follow the removed delete audit-path check)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `tests/mcp_servers/file/test_file_security_validation.py`
