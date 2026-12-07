## Goal
Update the file-delete health posture tests so they no longer expect `server.audit_log_writable`, the audit path constant or the `audit_log_path_configured` view key, and assert their absence (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`tests/mcp_servers/file/test_file_delete_health_posture.py` only.

## Assumptions
- Phase 2 rows apply in sequence: the contract, the delete service, the delete server and the write service first, then the test rows, so the file-server tests are run after the code rows are applied.
- The deleted startup-failure test covered only the removed check; the root-directory startup failure test keeps covering the bind gate.
- The posture builder and the view take the config only after the server row is applied.

## Design decisions
- Replace the positive expectations with negative assertions (the check id and the view key are absent) so a reintroduction fails the test.
- Rename the one test whose name mentions the audit path, because the assertion no longer covers it.

## Alternatives considered
N/A: the tests pin removed behavior; deleting them without negative assertions would leave the removal unguarded.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_delete_health_posture.py`
### Procedure
1. Remove `server.audit_log_writable` from the module-level `_DELETE_CHECK_IDS` set and delete the `_BROKEN_AUDIT_PATH` constant.
2. In `test_published_check_ids_cover_file_delete_s_own_rules`, keep the subset assertion and add an assertion that `server.audit_log_writable` is not among the published check ids.
3. In `test_block_carries_no_allowed_dir_audit_path_or_token`, drop `delete_server.AUDIT_LOG_PATH` from the forbidden list and rename the test to `test_block_carries_no_allowed_dir_or_token` (new).
4. In `TestFingerprintView.test_view_carries_counts_and_presence_flags`, call `delete_server._delete_security_view(delete_server._cfg)` with the config only and replace the `audit_log_path_configured` assertion with an assertion that the key is absent; update the class docstring that says the view hashes the audit path.
5. Delete `test_unwritable_audit_log_is_a_startup_failure`.

### Method
Test edits only. After editing, run ruff to remove any import that became unused.

### Details
- The root-directory test in the same class (`test_root_allowed_dir_is_a_startup_failure`) is untouched and still proves a failed check blocks the bind.
- The fingerprint tests assert the format and that it changes with the `allowed_dirs` count; neither depends on the removed key.
- Correction (adversarial verification): the module docstring said the row does not detect "a log directory that becomes unwritable after startup", which describes the removed check; reworded to a startup-time statement. Findings recorded without change: `test_view_carries_counts_and_presence_flags` keeps its name although no presence flag remains in the view (procedure prescribes only the step 3 rename), and `mypy` reports two pre-existing `arg-type` errors on the unchanged `_posture_with()` helper (line 62), outside the gate's mypy scope (`scripts/ tests/eventbus tools`).

## Compatibility considerations
N/A: test-only; the production behavior change is in the code rows.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit together with the code rows.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on `tests/mcp_servers/file/test_file_delete_health_posture.py`.
- `uv run pytest tests/mcp_servers/file/test_file_delete_health_posture.py -q` with at least one collected test, after the code rows are applied.
- `rg -n "audit_log_writable|AUDIT_LOG_PATH|_BROKEN_AUDIT_PATH" tests/mcp_servers/file/test_file_delete_health_posture.py` matches only the new negative assertion.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The tests no longer reference the removed check, constant or view key except in negative assertions (REQ-003).
- The module passes against the Phase 2 code rows (REQ-003).

## Out of Scope
- The production modules and the contract (their own rows).
- Tests for github-mcp, which keeps its check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-102840 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). All 5 procedure steps applied. Corrections recorded in Details: module docstring reworded (stale unwritable-log-directory claim). Findings: test name test_view_carries_counts_and_presence_flags kept per procedure scope. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-103203 | This row is itself the test row; no additional test file. pytest tests/mcp_servers/file/test_file_delete_health_posture.py: 12 passed (run after code rows 02-04 were applied). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-103203 | ruff format/check pass; mypy reports two pre-existing arg-type findings on the unchanged _posture_with() helper, outside the gate mypy scope. rg matches only the new negative assertion. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A. |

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
- **Requirement ID**: REQ-003 (health posture tests follow the removed delete audit-path check)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `tests/mcp_servers/file/test_file_delete_health_posture.py`
