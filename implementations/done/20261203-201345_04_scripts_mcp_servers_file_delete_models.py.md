## Goal

Add the structured `write_outcome` (new) field to `DeleteFileResponse` and `DeleteDirectoryResponse` so the service carries the outcome as a typed slot, per `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Same optional-field convention as document 01 (empty default means no classified outcome).

## Design decisions

- Typed with `WriteOutcome`; `mcp_servers.file.delete_models -> shared.write_outcome` is the contract-legal direction (Plan Design).

## Alternatives considered

- Rely on the `file_info`/`dir_info` display strings only: rejected — the formatter drops them for control flow (REQ-005, issue's `Needs confirmation` finding resolved at `scripts/mcp_servers/file/delete_formatter.py:22-26`).

## Compatibility considerations

- Existing constructors gain an optional keyword; no caller changes required (AC-4).

## Security considerations

- N/A: model field addition only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_models.py`

### Procedure
Add the `write_outcome` (new) field to `DeleteFileResponse` and `DeleteDirectoryResponse`, typed with `WriteOutcome`, default `""`.

### Method
Extend the model field lists at lines 84-89 (`DeleteFileResponse`: `path`, `deleted`, `file_info`); mirror the same field on the directory response.

### Details

- This row provides the typed slot only; the value is set by document 05.

## Validation plan

- Model field populated by the service: `uv run pytest tests/mcp_servers/file/test_delete_service.py` (standalone test row, document 13).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- Both response models expose the typed field with an empty default; document 13's assertions pass.

## Out of Scope

- No producer logic here; no display text changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214242 | 20261203-214242 | Field added on both response models with the empty-string default (WriteOutcome or Literal, since the empty string is not a WriteOutcome member) |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Pins live in document 13 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 | ruff/format, mypy, lint-imports and gates pass; full suite at end of batch |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Related target files**: `scripts/mcp_servers/file/delete_models.py`
