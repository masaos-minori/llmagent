## Goal

Add the File-write and File-delete posture sections to the file-write/file-delete/shell document (REQ-001, named posture checks; REQ-002, failure behavior by reference).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Section serialization: this row writes only posture sections; the write-audit policy section is owned by the filemcp005 plan and stays out of scope here.
- Section serialization with the frozen filemcp001 plan applies to validation/schema sections, not to this posture section.

## Design decisions

- Name each server's real check set and link to `mcp_02_02` and ADR-004 for handling; do not restate the 503 or pre-bind refusal rules.

## Alternatives considered

- N/A: docs-only addition.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure
- Add a File-write posture subsection and a File-delete posture subsection next to the existing shell-mcp posture content (line 88 covers shell-mcp only).

### Method
- File-write: the two shared base checks (`scripts/mcp_servers/file/common.py:137`) plus `server.max_write_bytes` and `server.write_dirs_writable` (`scripts/mcp_servers/file/write_security_validation.py:32-87`).
- File-delete: the two shared base checks plus `server.allowed_root_protected` (`scripts/mcp_servers/file/delete_service.py:387`) and `server.audit_log_writable` (`scripts/mcp_servers/file/delete_service.py:418`).
- State pre-bind refusal by reference (refusal log lines `write_server.py:288`, `delete_server.py:309`) via links to `mcp_02_02` and ADR-004.

### Details
- The correction from adversarial verification (2026-12-03) applies: write and delete are not base-checks-only; name each server's own checks.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A: descriptive text only; no sensitive values are copied.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_write_health_posture.py tests/mcp_servers/file/test_file_delete_health_posture.py` passes; named check ids match the code.
- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- Both subsections name the real check sets per server and link for handling; checkers report no findings (AC-1, AC-2).

## Out of Scope

- The write dedicated-audit policy section (filemcp005 plan); shell-mcp's existing posture content; validation/schema sections (filemcp001 plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-231512 | 20261203-231611 | Files: docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md; File-write and File-delete Security Posture subsections added |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-231611 | 20261203-231611 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted tests 26 passed |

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
- **Requirement ID**: `REQ-001` (named posture checks), `REQ-002` (failure behavior by reference)
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-161710_filemcp004_file-posture-config-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-222718
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
