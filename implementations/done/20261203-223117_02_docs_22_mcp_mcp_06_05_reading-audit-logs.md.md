## Goal

Correct the File write dedicated-record description in the audit-log reading guide: no standalone `path=` field; the path appears inside the `before=`/`after=` state values (REQ-002, field description mismatch).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The delete-record description (line 43 area) already matches `scripts/mcp_servers/file/delete_service.py:100-101` and needs no change.

## Design decisions

- Align the description with the record format in `scripts/mcp_servers/file/write_service.py:137`, not with the summary comment.

## Alternatives considered

- N/A: docs-only correction.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
- Correct the File write dedicated-record description at line 45 (and the matching heading comment in the grep example) so `path` is no longer listed as a standalone component.

### Method
- State that the record carries `op`, `before`, `after`, and `user`, with the path appearing inside the state values (`path=<p>,size=<n>`), per `write_service.py:137`.

### Details

- The layer list elsewhere in the document stays as is; only the write-record component description changes.

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A: descriptive text only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_write_mcp_service.py` — `test_successful_write_emits_audit_record_with_before_after_and_user` confirms the field shape.
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py`, `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- The write-record description matches the implementation and the cited test; checkers report no findings (AC-2).

## Out of Scope

- The delete-record description; `security_02` (no change needed, claim not reproduced); the combined `22_mcp_all` document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-232317 | 20261203-232341 | Files: docs/22_mcp/mcp_06_05_reading-audit-logs.md; write-record comment corrected - no standalone path field, path appears inside before/after state values |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-232341 | 20261203-232341 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted test 56 passed |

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
- **Requirement ID**: `REQ-002` (File write record field description)
- **Source issue**: `issues/20261130-093457_filemcp005_audit-docs-write-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-162547_filemcp005_audit-docs-write-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-223117
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
