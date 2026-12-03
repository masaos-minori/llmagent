## Goal

Assert that the structured outcome is set on file and directory completion-audit failures, pinning the producer on the typed field, per `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Asserts against the field added in document 04 and the producer behavior in document 05; this document is referenced by both rows, so it is a standalone test row.

## Design decisions

- Pins the typed field, not the display text (the display-text path is already covered by `tests/mcp_servers/file/test_delete_formatter.py`, companion of document 07).

## Alternatives considered

- N/A: test-only row.

## Compatibility considerations

- N/A: test-only change.

## Security considerations

- N/A: test-only change.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`tests/mcp_servers/file/test_delete_service.py`

### Procedure
Add assertions that a completion-audit failure after a landed deletion sets `write_outcome` to the `applied_audit_failed` member on both the file and directory response paths.

### Method
Extend the existing failure-path fixtures; keep current behavior tests for normal successes (empty default, AC-4).

### Details

- Covers Plan rows 4 and 5; no source-file modification.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_delete_service.py`; full sequence per `rules/toolchain.md`.

## Completion criteria

- Both producer paths are pinned on the typed field; the fail-closed intent-audit tests remain green.

## Out of Scope

- End-to-end response assertions (document 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214202 | 20261203-214202 | Typed-field pins added on both producer paths; 4 dispatch-handler pins updated to unpack the text-plus-outcome pair (blast radius recorded in document 05) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 | Targeted tests pass (tests/mcp_servers/file/, 486 passed 2 skipped); full suite at end of batch |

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
- **Requirement ID**: `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `tests/mcp_servers/file/test_delete_service.py`
