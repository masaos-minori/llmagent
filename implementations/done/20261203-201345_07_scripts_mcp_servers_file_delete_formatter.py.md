## Goal

Render the audit-failure warning from the structured outcome so display text stays secondary and control flow never parses text, per `REQ-005` (formatter output, no text-parsing control flow).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The formatter receives the response models from document 04, which now carry the typed `write_outcome` field.

## Design decisions

- Authoritative-vs-display rule (Plan Design): the formatter renders display text from the structured field, never the other way; this resolves the issue's `Needs confirmation` finding.

## Alternatives considered

- Keep reducing an applied `applied_audit_failed` call to a plain success string: rejected — the warning must derive from the structured outcome (Plan evidence at lines 22-26).

## Compatibility considerations

- Dry-run text output is unchanged (Plan Validation plan).

## Security considerations

- N/A: display formatting only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_formatter.py`

### Procedure

- In `format_file_result` and `format_directory_result`, derive the audit-failure warning from the `write_outcome` field instead of the `file_info`/`dir_info` display strings.

### Method
- Verified sites: lines 22-26 and 29-33 use the display fields only on the dry-run branch; add the structured-field branch for applied calls with a failed completion audit.

### Details

- Keep the warning wording consistent with the filemcp002-resolved wording; the pending filemcp005 wording finalizes after this plan (Plan Assumptions).
- Warning wording fixed at implementation (2026-12-03): `Deleted: {path} (applied_audit_failed: audit record not written; do not retry)` and the `Directory deleted:` equivalent, matching the github-mcp precedent (`scripts/mcp_servers/github/github_server.py:267`, "The write was applied; do not retry"). The exact strings are pinned in the companion test (row 15).

### Companion test files
- `tests/mcp_servers/file/test_delete_formatter.py` (row 15)
  - Procedure: assert the warning text comes from the structured outcome and control flow does not parse text.
  - Validation: `uv run pytest tests/mcp_servers/file/test_delete_formatter.py`

## Validation plan

- Warning from structured outcome; dry-run text unchanged, via the companion test above; full sequence per `rules/toolchain.md`.

## Completion criteria

- An applied `applied_audit_failed` call renders the warning from the structured field; no control-flow path reads display text.

## Out of Scope

- The combined `22_mcp_all` document is not regenerated (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214202 | 20261203-214202 | Structured-field branch added on the applied path; warning wording recorded in Details |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Companion test (row 15) executed in this procedure: 4 pins added (both paths, display-text-alone negative cases) |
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
- **Requirement ID**: `REQ-005` (formatter output, no text-parsing control flow)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/file/delete_formatter.py`, `tests/mcp_servers/file/test_delete_formatter.py`
