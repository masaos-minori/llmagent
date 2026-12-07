## Goal
Remove the `AUDIT_LOG_PATH` import, the `audit_log_path` parameters and the `audit_log_path_configured` view key from the file-delete server (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`scripts/mcp_servers/file/delete_server.py` only: the import, `_delete_security_view()`, `_build_security_posture()` and their call sites. The `_audit_log_safe` helper is untouched.

## Assumptions
- `audit_log_path_configured` is read by one test only (`tests/mcp_servers/file/test_file_delete_health_posture.py`, its own row); no document or other module reads it (consumer scan, Plan Step 3).
- The fingerprint is computed from the view, so the fingerprint value of the shipped config changes once; no test pins its value.
- This row follows the delete service row: `validate_file_delete_security()` no longer takes an audit path.

## Design decisions
- Drop the parameter from `_delete_security_view()` and `_build_security_posture()` instead of ignoring it, so the view and the validator agree on one input (`cfg`).
- Do not rename the helper functions; tests call them by name.

## Alternatives considered
N/A: the view key and the parameters exist only for the removed check.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_server.py`
### Procedure
1. Remove `AUDIT_LOG_PATH` from the `from mcp_servers.file.delete_service import (...)` block.
2. Change `_delete_security_view(cfg, audit_log_path)` to take `cfg` only, delete the `audit_log_path_configured` entry, and update its docstring (the sentence that names the audit log path).
3. Change `_build_security_posture(cfg, audit_log_path=AUDIT_LOG_PATH)` to take `cfg` only, pass `_delete_security_view(cfg)` and `validate_file_delete_security(cfg)`.
4. Confirm the module-level `_security_posture = _build_security_posture(_cfg)` call still type-checks.

### Method
Signature and call-site edits plus one dictionary key removal; no new logic.

### Details
- The view keeps `own_config_file` and `allowed_dirs_count`; both are non-secret counts and names.
- `_build_security_posture` accepts `cfg` as a parameter because `FileDeleteConfig` is frozen; that property is unchanged.
- Correction (adversarial verification, owner decision 2026-12-07): the module docstring line 8 claimed "All operations are audit-logged to /opt/llm/logs/delete_audit.log", a stale claim about the retired file; rewritten to the contract-record model in this row.

## Compatibility considerations
The health security block of file-delete-mcp no longer publishes the `server.audit_log_writable` check (it follows the contract row), and the fingerprint inputs lose one key. The shipped config still validates.

## Security considerations
N/A: the removed key was a presence flag for a path; no secret or authorization changes. `auth_token` and `allowed_dirs` values remain out of the view.

## Rollback considerations
N/A: revert the commit together with the service and contract rows.

## Validation plan
- `uv run ruff format` and `uv run ruff check` on `scripts/mcp_servers/file/delete_server.py`, `uv run mypy scripts/mcp_servers/file/delete_server.py`, `uv run bandit scripts/mcp_servers/file/delete_server.py`.
- After the test rows are applied: `uv run pytest tests/mcp_servers/file/test_file_delete_health_posture.py -q`.
- `rg -n "AUDIT_LOG_PATH|audit_log_path" scripts/mcp_servers/file/delete_server.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The server imports no audit path constant, takes no audit path parameter and publishes no `audit_log_path_configured` key (REQ-003).
- The module still builds its posture at import time without error (REQ-003).

## Out of Scope
- `_audit_log_safe` and the audit append path of the delete handlers.
- The service module, the contract and the tests (their own rows).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-102108 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Applied: import line, _delete_security_view(cfg) + key removal + docstring clause, _build_security_posture(cfg), both call sites. New finding (reported, not applied): the module docstring line 8 still says 'All operations are audit-logged to /opt/llm/logs/delete_audit.log', a stale claim about the retired file; the code emits records through the client (_audit_log_safe). This row's scope does not cover the docstring; awaiting owner decision. Also note the view loses a key, so the shipped fingerprint changes once (no test pins it). |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-102108 | No test edits in this row (row 07 owns tests/mcp_servers/file/test_file_delete_health_posture.py, currently an import error until its row runs). Import-time posture call verified statically: `_build_security_posture(_cfg)` matches the one-parameter signature and mypy reports no issue. A live import of the module fails here for an unrelated reason (`MCP_FILE_DELETE_AUTH_TOKEN` not set in this environment), so runtime verification is deferred to row 07. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-102108 | ruff format/check, mypy, bandit pass (bandit: one pre-existing low-severity finding in the dispatch handler). rg for the audit-path patterns returns no match (completion criteria met). Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A: health-view wording is owned by Plan rows 13-19. |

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
- **Requirement ID**: REQ-003 (retire the delete audit path from the published health view)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `scripts/mcp_servers/file/delete_server.py`
